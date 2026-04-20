"""Performance tests — 100-book shelf ranking should complete in < 500ms."""

import time
import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import get_db
from app.main import app

AUTH = {"Authorization": "Bearer dev-token"}

TAG_POOLS = [
    ["fiction", "literary", "classics"],
    ["science fiction", "adventure", "dystopian"],
    ["philosophy", "self-help", "mindfulness"],
    ["psychology", "science", "nonfiction"],
    ["mystery", "thriller", "crime"],
    ["history", "biography", "memoir"],
    ["fantasy", "magic", "epic"],
    ["romance", "drama", "contemporary"],
    ["horror", "supernatural", "gothic"],
    ["poetry", "literary", "short stories"],
]


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _seed_100_books():
    """Seed the database with 100 books with varied tags and priorities."""
    db = await get_db()
    now = datetime.now(UTC).isoformat()

    for i in range(100):
        book_id = str(uuid.uuid4())
        tags = TAG_POOLS[i % len(TAG_POOLS)]
        priority = (i % 5) + 1

        await db.execute(
            """INSERT INTO books
            (id, title, author, user_priority, status, added_at, last_interacted_at)
            VALUES (?, ?, ?, ?, 'want_to_read', ?, ?)""",
            (book_id, f"Book {i + 1}", f"Author {i + 1}", priority, now, now),
        )

        for position, tag in enumerate(tags):
            tag_id = str(uuid.uuid4())
            await db.execute(
                """INSERT OR IGNORE INTO book_tags
                (id, book_id, tag, position, source) VALUES (?, ?, ?, ?, 'api')""",
                (tag_id, book_id, tag, position),
            )

    await db.commit()


async def test_100_book_ranking_under_500ms(client: AsyncClient):
    """Ranking 100 books should complete in under 500ms (backend only)."""
    await _seed_100_books()

    # Submit a mood to enable ranking
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "🤓"},
            headers=AUTH,
        )
    assert resp.status_code == 200

    # Time the ranked shelf request
    start = time.perf_counter()
    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 100
    assert elapsed_ms < 500, f"Ranking 100 books took {elapsed_ms:.0f}ms (limit: 500ms)"

    # Verify all books are ranked
    for book in data["books"]:
        assert book["rank"] is not None
        assert book["final_score"] is not None


async def test_100_book_unranked_shelf_fast(client: AsyncClient):
    """Fetching 100 books unranked should be even faster."""
    await _seed_100_books()

    start = time.perf_counter()
    resp = await client.get("/api/v1/books", headers=AUTH)
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert resp.status_code == 200
    assert resp.json()["total"] == 100
    assert elapsed_ms < 200, f"Unranked shelf took {elapsed_ms:.0f}ms (limit: 200ms)"
