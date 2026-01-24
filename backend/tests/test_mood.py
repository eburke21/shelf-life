"""Tests for mood check-in — interpretation, fallback, storage, and API."""

import json
from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.mood_service import interpret_mood
from app.utils.mood_defaults import EMOJI_MOOD_MAP, get_fallback_mood

AUTH = {"Authorization": "Bearer dev-token"}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ─── Fallback Map ─────────────────────────────────────────────────────


def test_fallback_known_emoji():
    mood = get_fallback_mood("😤")
    assert mood["energy"] == 0.3
    assert mood["valence"] == -0.6
    assert mood["cognitive_load"] == 0.8
    assert len(mood["preferred_tags"]) > 0


def test_fallback_unknown_emoji():
    mood = get_fallback_mood("🦄")
    assert mood["energy"] == 0.0
    assert mood["valence"] == 0.0
    assert mood["cognitive_load"] == 0.5


def test_all_12_emojis_mapped():
    expected = ["😊", "😤", "😴", "🤓", "😢", "🥳", "😌", "🤯", "😶", "🔥", "🌧️", "💪"]
    for emoji in expected:
        assert emoji in EMOJI_MOOD_MAP


# ─── Claude Interpretation ────────────────────────────────────────────


def _mock_claude_response(content: str) -> MagicMock:
    """Create a mock Anthropic client that returns given content."""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_content_block = MagicMock()
    mock_content_block.text = content
    mock_response.content = [mock_content_block]
    mock_client.messages.create.return_value = mock_response
    return mock_client


VALID_MOOD_JSON = json.dumps(
    {
        "energy": -0.3,
        "valence": -0.5,
        "cognitive_load": 0.2,
        "preferred_tags": ["meditative", "short", "nonfiction", "nature", "humor"],
        "summary": "Low energy and stressed — wants something light",
    }
)


@patch("app.services.mood_service.settings")
async def test_interpret_mood_claude_success(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = _mock_claude_response(VALID_MOOD_JSON)

    with patch(
        "app.services.mood_service.anthropic.Anthropic",
        return_value=mock_client,
    ):
        mood, raw, used_fallback = await interpret_mood("😤", "long day")

    assert not used_fallback
    assert mood.energy == -0.3
    assert mood.valence == -0.5
    assert mood.cognitive_load == 0.2
    assert "meditative" in mood.preferred_tags
    assert raw == VALID_MOOD_JSON


@patch("app.services.mood_service.settings")
async def test_interpret_mood_invalid_json_falls_back(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = _mock_claude_response("not valid json at all")

    with patch(
        "app.services.mood_service.anthropic.Anthropic",
        return_value=mock_client,
    ):
        mood, raw, used_fallback = await interpret_mood("😤")

    assert used_fallback
    assert raw is None
    assert mood.energy == 0.3  # Static map value for 😤


@patch("app.services.mood_service.settings")
async def test_interpret_mood_api_error_falls_back(mock_settings):
    mock_settings.anthropic_api_key = "test-key"
    mock_client = MagicMock()
    mock_client.messages.create.side_effect = Exception("API down")

    with patch(
        "app.services.mood_service.anthropic.Anthropic",
        return_value=mock_client,
    ):
        # The generic Exception won't be caught by the specific handlers,
        # so let's use the proper anthropic error
        import anthropic as anthropic_module

        mock_client.messages.create.side_effect = anthropic_module.APIError(
            message="API down",
            request=MagicMock(),
            body=None,
        )
        mood, raw, used_fallback = await interpret_mood("😤")

    assert used_fallback
    assert raw is None


async def test_interpret_mood_no_api_key_falls_back():
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        mood, raw, used_fallback = await interpret_mood("😊")

    assert used_fallback
    assert raw is None
    assert mood.energy == 0.5  # Static map value for 😊


async def test_interpret_mood_unknown_emoji_falls_back():
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        mood, raw, used_fallback = await interpret_mood("🦄")

    assert used_fallback
    assert mood.energy == 0.0  # Neutral default
    assert mood.valence == 0.0


# ─── API Integration ──────────────────────────────────────────────────


async def test_submit_mood(client: AsyncClient):
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "😊"},
            headers=AUTH,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["mood_log_id"]
    assert data["mood_vector"]["energy"] == 0.5
    assert data["used_fallback"] is True


async def test_submit_mood_with_text(client: AsyncClient):
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "😤", "text": "long day at work"},
            headers=AUTH,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["mood_vector"]["valence"] == -0.6


async def test_get_latest_mood_empty(client: AsyncClient):
    resp = await client.get("/api/v1/mood/latest", headers=AUTH)
    assert resp.status_code == 200
    assert resp.json() is None


async def test_get_latest_mood_after_submit(client: AsyncClient):
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        await client.post(
            "/api/v1/mood",
            json={"emoji": "😊"},
            headers=AUTH,
        )

    resp = await client.get("/api/v1/mood/latest", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["emoji"] == "😊"
    assert data["energy"] == 0.5


async def test_mood_history_reverse_chronological(client: AsyncClient):
    emojis = ["😊", "😤", "🤓"]
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        for emoji in emojis:
            await client.post(
                "/api/v1/mood",
                json={"emoji": emoji},
                headers=AUTH,
            )

    resp = await client.get("/api/v1/mood/history?limit=10", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3
    # Most recent first
    assert data[0]["emoji"] == "🤓"
    assert data[1]["emoji"] == "😤"
    assert data[2]["emoji"] == "😊"


async def test_mood_history_respects_limit(client: AsyncClient):
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        for emoji in ["😊", "😤", "🤓"]:
            await client.post(
                "/api/v1/mood",
                json={"emoji": emoji},
                headers=AUTH,
            )

    resp = await client.get("/api/v1/mood/history?limit=2", headers=AUTH)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_mood_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/api/v1/mood",
        json={"emoji": "😊"},
    )
    assert resp.status_code == 401


async def test_mood_latest_requires_auth(client: AsyncClient):
    resp = await client.get("/api/v1/mood/latest")
    assert resp.status_code == 401


async def test_mood_history_requires_auth(client: AsyncClient):
    resp = await client.get("/api/v1/mood/history")
    assert resp.status_code == 401
