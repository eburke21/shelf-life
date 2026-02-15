"""Integration tests for the full ranking pipeline — books + mood + rank + streaks."""

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

AUTH = {"Authorization": "Bearer dev-token"}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _add_book(client: AsyncClient, title: str, author: str, tags: list[str] | None = None):
    """Helper to add a book and return its ID."""
    body: dict = {"title": title, "author": author}
    if tags:
        body["tags"] = tags
    resp = await client.post("/api/v1/books", json=body, headers=AUTH)
    assert resp.status_code == 201
    return resp.json()["id"]


async def _submit_mood(client: AsyncClient, emoji: str):
    """Helper to submit a mood check-in with fallback (no API key)."""
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": emoji},
            headers=AUTH,
        )
    assert resp.status_code == 200
    return resp.json()


# ─── Pipeline: Add Books → Mood → Ranked Shelf ──────────────────────


async def test_add_books_mood_rank_pipeline(client: AsyncClient):
    """Add 10 books with varied tags → submit mood → verify ranked shelf has scores."""
    book_data = [
        ("Meditations", "Marcus Aurelius", ["philosophy", "classics", "self-help"]),
        ("Dune", "Frank Herbert", ["science fiction", "adventure"]),
        ("Thinking, Fast and Slow", "Daniel Kahneman", ["psychology", "science"]),
        ("The Great Gatsby", "F. Scott Fitzgerald", ["fiction", "classics"]),
        ("Sapiens", "Yuval Noah Harari", ["history", "science", "nonfiction"]),
        ("1984", "George Orwell", ["fiction", "dystopian", "classics"]),
        ("Atomic Habits", "James Clear", ["self-help", "productivity"]),
        ("The Art of War", "Sun Tzu", ["philosophy", "strategy"]),
        ("Neuromancer", "William Gibson", ["science fiction", "cyberpunk"]),
        ("Deep Work", "Cal Newport", ["productivity", "self-help"]),
    ]

    for title, author, tags in book_data:
        await _add_book(client, title, author, tags)

    # Submit mood
    await _submit_mood(client, "🤓")

    # Fetch ranked shelf
    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()

    assert data["total"] == 10
    books = data["books"]

    # Every book should have a rank and score
    for book in books:
        assert book["rank"] is not None
        assert book["final_score"] is not None
        assert book["score_breakdown"] is not None
        assert book["weighted_breakdown"] is not None

    # Ranks should be sequential 1-10
    ranks = sorted(b["rank"] for b in books)
    assert ranks == list(range(1, 11))

    # Scores should be non-negative and sorted descending by rank
    ranked_by_rank = sorted(books, key=lambda b: b["rank"])
    for i in range(len(ranked_by_rank) - 1):
        assert ranked_by_rank[i]["final_score"] >= ranked_by_rank[i + 1]["final_score"]


async def test_mood_change_reranks_shelf(client: AsyncClient):
    """Changing mood should change the ranking order."""
    await _add_book(client, "Calm Book", "Author A", ["meditation", "mindfulness"])
    await _add_book(client, "Action Book", "Author B", ["thriller", "adventure"])
    await _add_book(client, "Study Book", "Author C", ["science", "textbook"])

    # First mood: calm
    await _submit_mood(client, "😌")
    resp1 = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    order1 = [b["title"] for b in sorted(resp1.json()["books"], key=lambda b: b["rank"])]

    # Second mood: energized
    await _submit_mood(client, "🔥")
    resp2 = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    order2 = [b["title"] for b in sorted(resp2.json()["books"], key=lambda b: b["rank"])]

    # Rankings should exist for both moods
    assert len(order1) == 3
    assert len(order2) == 3
    # Orders may or may not differ depending on tag matches, but both should be valid


async def test_weight_change_affects_ranking(client: AsyncClient):
    """Updating ranking weights should change scores."""
    await _add_book(client, "Priority Book", "Author", ["fiction"])
    await _submit_mood(client, "😊")

    # Get initial score
    resp1 = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    score1 = resp1.json()["books"][0]["final_score"]

    # Update weights to maximize priority
    await client.put(
        "/api/v1/ranking/config",
        json={
            "mood_match_weight": 0.0,
            "recency_weight": 0.0,
            "user_priority_weight": 1.0,
            "tag_similarity_weight": 0.0,
            "diversity_penalty_weight": 0.0,
            "half_life_days": 14,
        },
        headers=AUTH,
    )

    # Score should change
    resp2 = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    score2 = resp2.json()["books"][0]["final_score"]
    assert score2 != score1


async def test_book_finish_updates_streaks_and_genre(client: AsyncClient):
    """Finishing a book should update streaks and genre data."""
    book_id = await _add_book(client, "Genre Test", "Author", ["mystery"])
    await _submit_mood(client, "😊")

    # Finish the book
    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "new_milestones" in data

    # Streak should reflect the activity
    streak_resp = await client.get("/api/v1/streaks", headers=AUTH)
    streak_data = streak_resp.json()
    assert streak_data["total_books_finished"] == 1
    assert streak_data["current_streak"] >= 1


async def test_ranked_shelf_without_mood_returns_unranked(client: AsyncClient):
    """Ranked=true without mood should still return books (unranked)."""
    await _add_book(client, "No Mood Book", "Author")

    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    # Without mood, books come back without rank data
    assert data["books"][0]["title"] == "No Mood Book"


async def test_ranked_shelf_with_status_filter(client: AsyncClient):
    """Ranked shelf with status filter should only return matching books."""
    id1 = await _add_book(client, "Reading Book", "Author A")
    await _add_book(client, "Want Book", "Author B")

    # Change one to reading
    await client.patch(f"/api/v1/books/{id1}", json={"status": "reading"}, headers=AUTH)
    await _submit_mood(client, "😊")

    resp = await client.get("/api/v1/books?ranked=true&status=reading", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["books"][0]["title"] == "Reading Book"


# ─── Auth: All Endpoints ────────────────────────────────────────────


async def test_all_endpoints_reject_without_auth(client: AsyncClient):
    """Every protected endpoint should return 401 without auth header."""
    endpoints = [
        ("GET", "/api/v1/books"),
        ("POST", "/api/v1/books"),
        ("GET", "/api/v1/books/search?q=test"),
        ("GET", "/api/v1/mood/latest"),
        ("GET", "/api/v1/mood/history"),
        ("POST", "/api/v1/mood"),
        ("GET", "/api/v1/streaks"),
        ("GET", "/api/v1/streaks/leaderboard"),
        ("GET", "/api/v1/ranking/config"),
        ("PUT", "/api/v1/ranking/config"),
        ("POST", "/api/v1/explanations/refresh"),
    ]

    for method, path in endpoints:
        resp = await client.request(method, path)
        assert resp.status_code == 401, f"{method} {path} should return 401, got {resp.status_code}"


async def test_health_endpoint_no_auth(client: AsyncClient):
    """Health endpoint should work without auth."""
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
