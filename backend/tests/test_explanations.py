"""Tests for explanation generation, caching, and refresh endpoint."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.explanation import BookExplanation
from app.services.explanation_service import (
    _truncate_at_sentence,
    cache_explanations,
    generate_explanations_batch,
    get_cached_explanation,
    get_cached_explanations,
)

AUTH = {"Authorization": "Bearer dev-token"}

SAMPLE_BOOKS = [
    {
        "id": "book-1",
        "title": "Dune",
        "author": "Frank Herbert",
        "tags": ["sci-fi", "adventure"],
        "rank": 1,
        "final_score": 0.85,
        "top_factor": "mood_match",
        "score_breakdown": {
            "mood_match": 0.9,
            "recency_decay": 0.7,
            "user_priority": 0.8,
        },
    },
    {
        "id": "book-2",
        "title": "The Bell Jar",
        "author": "Sylvia Plath",
        "tags": ["literary-fiction", "memoir"],
        "rank": 2,
        "final_score": 0.72,
        "top_factor": "user_priority",
        "score_breakdown": None,
    },
]

VALID_EXPLANATION_JSON = json.dumps(
    [
        {
            "book_id": "book-1",
            "explanation": "Your adventurous mood pairs perfectly with Dune's epic scope.",
            "signals_used": ["mood_match", "priority"],
        },
        {
            "book_id": "book-2",
            "explanation": "A contemplative read that matches your reflective energy.",
            "signals_used": ["mood_match"],
        },
    ]
)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _mock_claude_response(content: str) -> MagicMock:
    """Create a mock AsyncAnthropic client whose messages.create awaits to a fixed response."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_content_block = MagicMock()
    mock_content_block.text = content
    mock_response.content = [mock_content_block]
    mock_client.messages.create = AsyncMock(return_value=mock_response)
    return mock_client


# ─── Sentence Truncation ─────────────────────────────────────────────


def test_truncate_at_sentence_under_limit():
    text = "Short sentence."
    assert _truncate_at_sentence(text, 280) == "Short sentence."


def test_truncate_at_sentence_boundary():
    text = "First sentence. Second sentence that is very long and will be cut."
    result = _truncate_at_sentence(text, 30)
    assert result == "First sentence."


def test_truncate_no_sentence_boundary():
    text = "A" * 300
    result = _truncate_at_sentence(text, 280)
    assert len(result) == 280
    assert result.endswith("...")


def test_truncate_exclamation():
    text = "Wow! This is great but way too long for our purposes."
    result = _truncate_at_sentence(text, 10)
    assert result == "Wow!"


def test_truncate_question_mark():
    text = "Why? Because it matters a lot to the reader."
    result = _truncate_at_sentence(text, 10)
    assert result == "Why?"


# ─── Batch Generation ────────────────────────────────────────────────


@patch("app.services.explanation_service.settings")
async def test_generate_batch_success(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = _mock_claude_response(VALID_EXPLANATION_JSON)

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Feeling adventurous",
            mood_emoji="🔥",
        )

    assert len(results) == 2
    assert results[0].book_id == "book-1"
    assert "Dune" in results[0].explanation
    assert results[1].book_id == "book-2"


@patch("app.services.explanation_service.settings")
async def test_generate_batch_no_api_key(mock_settings):
    mock_settings.anthropic_api_key = ""
    results = await generate_explanations_batch(
        books=SAMPLE_BOOKS,
        mood_summary="Feeling calm",
        mood_emoji="😌",
    )
    assert results == []


@patch("app.services.explanation_service.settings")
async def test_generate_batch_api_error(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    import anthropic as anthropic_module

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(
        side_effect=anthropic_module.APIError(
            message="Server error",
            request=MagicMock(),
            body=None,
        )
    )

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Tired",
            mood_emoji="😴",
        )

    assert results == []


@patch("app.services.explanation_service.settings")
async def test_generate_batch_invalid_json(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = _mock_claude_response("not valid json")

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Happy",
            mood_emoji="😊",
        )

    assert results == []


@patch("app.services.explanation_service.settings")
async def test_generate_batch_non_list_json(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = _mock_claude_response('{"not": "a list"}')

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Happy",
            mood_emoji="😊",
        )

    assert results == []


@patch("app.services.explanation_service.settings")
async def test_generate_batch_filters_invalid_book_ids(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    bad_response = json.dumps(
        [
            {
                "book_id": "book-1",
                "explanation": "Valid explanation.",
                "signals_used": ["mood_match"],
            },
            {
                "book_id": "nonexistent-book",
                "explanation": "Should be filtered out.",
                "signals_used": [],
            },
        ]
    )
    mock_client = _mock_claude_response(bad_response)

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Energized",
            mood_emoji="💪",
        )

    assert len(results) == 1
    assert results[0].book_id == "book-1"


@patch("app.services.explanation_service.settings")
async def test_generate_batch_truncates_long_explanations(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    long_explanation = "A" * 300 + "."
    response = json.dumps(
        [
            {
                "book_id": "book-1",
                "explanation": long_explanation,
                "signals_used": ["mood_match"],
            },
        ]
    )
    mock_client = _mock_claude_response(response)

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        results = await generate_explanations_batch(
            books=SAMPLE_BOOKS,
            mood_summary="Ok",
            mood_emoji="😶",
        )

    assert len(results) == 1
    assert len(results[0].explanation) <= 280


# ─── Helpers ─────────────────────────────────────────────────────────


async def _create_mood(client: AsyncClient) -> str:
    """Submit a mood and return the mood_log_id."""
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "😊"},
            headers=AUTH,
        )
    return resp.json()["mood_log_id"]


async def _create_book(client: AsyncClient, title: str = "Test Book") -> str:
    """Add a book and return its id."""
    resp = await client.post(
        "/api/v1/books",
        json={"title": title, "author": "Test Author"},
        headers=AUTH,
    )
    return resp.json()["id"]


# ─── Caching ─────────────────────────────────────────────────────────


async def test_cache_and_retrieve(client: AsyncClient):
    book_id_1 = await _create_book(client, "Book One")
    book_id_2 = await _create_book(client, "Book Two")
    mood_log_id = await _create_mood(client)

    explanations = [
        BookExplanation(
            book_id=book_id_1,
            explanation="Great for your mood.",
            signals_used=["mood_match"],
        ),
        BookExplanation(
            book_id=book_id_2,
            explanation="A calming read.",
            signals_used=["mood_match", "recency"],
        ),
    ]
    await cache_explanations(explanations, mood_log_id)

    result = await get_cached_explanations([book_id_1, book_id_2], mood_log_id)
    assert len(result) == 2
    assert result[book_id_1].explanation == "Great for your mood."
    assert result[book_id_2].signals_used == ["mood_match", "recency"]


async def test_cache_upsert(client: AsyncClient):
    book_id = await _create_book(client)
    mood_log_id = await _create_mood(client)

    exp1 = BookExplanation(
        book_id=book_id,
        explanation="Original explanation.",
        signals_used=["mood_match"],
    )
    await cache_explanations([exp1], mood_log_id)

    exp2 = BookExplanation(
        book_id=book_id,
        explanation="Updated explanation.",
        signals_used=["recency"],
    )
    await cache_explanations([exp2], mood_log_id)

    result = await get_cached_explanation(book_id, mood_log_id)
    assert result is not None
    assert result.explanation == "Updated explanation."
    assert result.signals_used == ["recency"]


async def test_cache_empty_list():
    await cache_explanations([], "mood-log-1")  # Should not raise


async def test_get_cached_no_results():
    result = await get_cached_explanations(["nonexistent"], "mood-log-1")
    assert result == {}


async def test_get_cached_single_not_found():
    result = await get_cached_explanation("nonexistent", "mood-log-1")
    assert result is None


async def test_cache_scoped_by_mood_log(client: AsyncClient):
    book_id = await _create_book(client)
    mood_log_id = await _create_mood(client)

    exp = BookExplanation(
        book_id=book_id,
        explanation="Mood 1 explanation.",
        signals_used=["mood_match"],
    )
    await cache_explanations([exp], mood_log_id)

    # Different mood_log_id should not find it
    result = await get_cached_explanation(book_id, "other-mood-log")
    assert result is None

    # Same mood_log_id should find it
    result = await get_cached_explanation(book_id, mood_log_id)
    assert result is not None


# ─── Refresh Endpoint ────────────────────────────────────────────────


async def test_refresh_no_mood_log(client: AsyncClient):
    book_id = await _create_book(client)
    resp = await client.post(
        "/api/v1/explanations/refresh",
        json={"book_ids": [book_id]},
        headers=AUTH,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["explanations"]) == 0
    assert book_id in data["failed"]


async def test_refresh_nonexistent_book(client: AsyncClient):
    await _create_mood(client)
    resp = await client.post(
        "/api/v1/explanations/refresh",
        json={"book_ids": ["nonexistent-id"]},
        headers=AUTH,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["explanations"]) == 0
    assert "nonexistent-id" in data["failed"]


@patch("app.services.explanation_service.settings")
async def test_refresh_success(mock_settings, client: AsyncClient):
    mock_settings.anthropic_api_key = "test-key"
    await _create_mood(client)
    book_id = await _create_book(client, "Dune")

    explanation_json = json.dumps(
        [
            {
                "book_id": book_id,
                "explanation": "Perfect for your current mood.",
                "signals_used": ["mood_match"],
            },
        ]
    )
    mock_client = _mock_claude_response(explanation_json)

    with patch(
        "app.services.explanation_service._get_client",
        return_value=mock_client,
    ):
        resp = await client.post(
            "/api/v1/explanations/refresh",
            json={"book_ids": [book_id]},
            headers=AUTH,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert len(data["explanations"]) == 1
    assert data["explanations"][0]["explanation"] == "Perfect for your current mood."
    assert data["failed"] == []


async def test_refresh_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/api/v1/explanations/refresh",
        json={"book_ids": ["some-id"]},
    )
    assert resp.status_code == 401


async def test_refresh_empty_book_ids(client: AsyncClient):
    resp = await client.post(
        "/api/v1/explanations/refresh",
        json={"book_ids": []},
        headers=AUTH,
    )
    assert resp.status_code == 422  # Validation error: min_length=1
