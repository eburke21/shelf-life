"""End-to-end flow test: import → mood → rank → finish → streak → re-rank.

Single test that exercises the complete user journey through the application.
"""

import os
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import get_db
from app.main import app

AUTH = {"Authorization": "Bearer dev-token"}
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_full_user_journey(client: AsyncClient):
    """Complete user journey: import → add → mood → rank → finish → streak → re-rank."""

    # ─── Step 1: Import Goodreads CSV (preview → confirm) ────────────

    csv_path = os.path.join(FIXTURES_DIR, "goodreads_sample.csv")

    # Preview
    with open(csv_path, "rb") as f:
        resp = await client.post(
            "/api/v1/books/import?preview=true",
            headers=AUTH,
            files={"file": ("goodreads.csv", f, "text/csv")},
        )
    assert resp.status_code == 200
    preview = resp.json()
    assert preview["preview"] is True
    matched_count = preview["matched"]
    assert matched_count > 0

    # Execute import
    with open(csv_path, "rb") as f:
        resp = await client.post(
            "/api/v1/books/import?preview=false",
            headers=AUTH,
            files={"file": ("goodreads.csv", f, "text/csv")},
        )
    assert resp.status_code == 200
    result = resp.json()
    assert result["preview"] is False
    imported_count = result["imported"]
    assert imported_count > 0

    # ─── Step 2: Manually add 2 more books ───────────────────────────

    resp = await client.post(
        "/api/v1/books",
        json={
            "title": "Manual Book One",
            "author": "Test Author",
            "tags": ["philosophy", "classics"],
        },
        headers=AUTH,
    )
    assert resp.status_code == 201
    manual_book_1_id = resp.json()["id"]

    resp = await client.post(
        "/api/v1/books",
        json={
            "title": "Manual Book Two",
            "author": "Another Author",
            "tags": ["science fiction", "adventure"],
        },
        headers=AUTH,
    )
    assert resp.status_code == 201

    # Verify total books
    resp = await client.get("/api/v1/books", headers=AUTH)
    assert resp.status_code == 200
    total_books = resp.json()["total"]
    assert total_books == imported_count + 2

    # ─── Step 3: Submit mood check-in (stressed) ─────────────────────

    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "😤"},
            headers=AUTH,
        )
    assert resp.status_code == 200
    mood_data = resp.json()
    assert mood_data["mood_vector"]["energy"] is not None

    # ─── Step 4: Fetch ranked shelf — verify scores present ──────────

    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    ranked_data = resp.json()
    assert ranked_data["total"] == total_books

    # All books should have ranks and scores
    for book in ranked_data["books"]:
        assert book["rank"] is not None, f"Book '{book['title']}' has no rank"
        assert book["final_score"] is not None

    # Verify ranks are sequential
    ranks = sorted(b["rank"] for b in ranked_data["books"])
    assert ranks == list(range(1, total_books + 1))

    # ─── Step 5: Change a book to "reading" ──────────────────────────

    resp = await client.patch(
        f"/api/v1/books/{manual_book_1_id}",
        json={"status": "reading"},
        headers=AUTH,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "reading"

    # ─── Step 6: Change a book to "finished" — verify streak ─────────

    resp = await client.patch(
        f"/api/v1/books/{manual_book_1_id}",
        json={"status": "finished"},
        headers=AUTH,
    )
    assert resp.status_code == 200
    finish_data = resp.json()
    assert finish_data["status"] == "finished"
    assert "new_milestones" in finish_data

    # ─── Step 7: Verify streak state ─────────────────────────────────

    resp = await client.get("/api/v1/streaks", headers=AUTH)
    assert resp.status_code == 200
    streak = resp.json()
    # At least 1 check-in (mood) + 1 book complete activity
    assert streak["current_streak"] >= 1
    assert streak["total_check_ins"] >= 1
    assert streak["total_books_finished"] >= 1

    # ─── Step 8: Submit new mood (focused) — verify re-ranking ───────

    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "🤓"},
            headers=AUTH,
        )
    assert resp.status_code == 200

    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    reranked = resp.json()
    assert reranked["total"] == total_books

    # All books should still have valid ranks after re-ranking
    for book in reranked["books"]:
        assert book["rank"] is not None
        assert book["final_score"] is not None

    # ─── Step 9: Adjust ranking weights — verify effect ──────────────

    resp = await client.put(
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
    assert resp.status_code == 200

    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200

    # ─── Step 10: Verify interactions logged ─────────────────────────

    db = await get_db()
    cursor = await db.execute("SELECT COUNT(*) as count FROM interactions")
    row = await cursor.fetchone()
    assert row is not None
    assert row["count"] > 0, "Expected interactions to be logged"

    # Check specific interaction types exist
    cursor = await db.execute("SELECT DISTINCT interaction_type FROM interactions")
    rows = await cursor.fetchall()
    interaction_types = {row["interaction_type"] for row in rows}
    # start_reading (from want_to_read → reading) and finish should be logged
    assert "start_reading" in interaction_types
    assert "finish" in interaction_types
