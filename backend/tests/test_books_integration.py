"""Integration tests for the books API — full CRUD, duplicates, tags, auth."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

AUTH = {"Authorization": "Bearer dev-token"}

SAMPLE_BOOK = {
    "title": "Shop Class as Soulcraft",
    "author": "Matthew B. Crawford",
    "cover_url": "https://covers.openlibrary.org/b/id/123-M.jpg",
    "description": "A book about manual work",
    "page_count": 256,
    "open_library_key": "/works/OL123W",
    "tags": ["Philosophy", "Work", "  craftsmanship  ", "philosophy"],
}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ─── CRUD Flow ────────────────────────────────────────────────────────


async def test_create_book(client: AsyncClient):
    resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Shop Class as Soulcraft"
    assert data["author"] == "Matthew B. Crawford"
    assert data["status"] == "want_to_read"
    assert data["user_priority"] == 3
    assert data["id"]
    assert data["added_at"]


async def test_create_and_get_book(client: AsyncClient):
    create_resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    book_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Shop Class as Soulcraft"
    assert data["id"] == book_id


async def test_get_book_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/books/nonexistent-id", headers=AUTH)
    assert resp.status_code == 404


async def test_list_books_empty(client: AsyncClient):
    resp = await client.get("/api/v1/books", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["books"] == []
    assert data["total"] == 0


async def test_list_books_after_create(client: AsyncClient):
    await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    resp = await client.get("/api/v1/books", headers=AUTH)
    data = resp.json()
    assert data["total"] == 1
    assert data["books"][0]["title"] == "Shop Class as Soulcraft"


async def test_list_books_filter_by_status(client: AsyncClient):
    await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)

    # Default status is want_to_read, so filtering by reading should be empty
    resp = await client.get("/api/v1/books?status=reading", headers=AUTH)
    assert resp.json()["total"] == 0

    resp = await client.get("/api/v1/books?status=want_to_read", headers=AUTH)
    assert resp.json()["total"] == 1


async def test_update_book_status(client: AsyncClient):
    create_resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    book_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "reading"},
        headers=AUTH,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "reading"


async def test_update_book_priority(client: AsyncClient):
    create_resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    book_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"user_priority": 5},
        headers=AUTH,
    )
    assert resp.status_code == 200
    assert resp.json()["user_priority"] == 5


async def test_update_book_not_found(client: AsyncClient):
    resp = await client.patch(
        "/api/v1/books/nonexistent",
        json={"status": "reading"},
        headers=AUTH,
    )
    assert resp.status_code == 404


async def test_delete_book(client: AsyncClient):
    create_resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    book_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 204

    # Verify it's gone
    resp = await client.get(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 404


async def test_delete_book_not_found(client: AsyncClient):
    resp = await client.delete("/api/v1/books/nonexistent", headers=AUTH)
    assert resp.status_code == 404


async def test_full_crud_flow(client: AsyncClient):
    """Create → read → update → verify update → delete → verify gone."""
    # Create
    resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    assert resp.status_code == 201
    book_id = resp.json()["id"]

    # Read
    resp = await client.get(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 200
    assert resp.json()["status"] == "want_to_read"

    # Update status
    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "reading"},
        headers=AUTH,
    )
    assert resp.json()["status"] == "reading"

    # Update to finished — should set finished_at
    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )
    assert resp.json()["status"] == "finished"
    assert resp.json()["finished_at"] is not None

    # Delete
    resp = await client.delete(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 204

    # Verify gone
    resp = await client.get(f"/api/v1/books/{book_id}", headers=AUTH)
    assert resp.status_code == 404


# ─── Duplicate Detection ─────────────────────────────────────────────


async def test_duplicate_by_open_library_key(client: AsyncClient):
    await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)

    # Same open_library_key
    resp = await client.post(
        "/api/v1/books",
        json={
            "title": "Different Title",
            "author": "Different Author",
            "open_library_key": "/works/OL123W",
        },
        headers=AUTH,
    )
    assert resp.status_code == 409
    assert resp.json()["detail"]["error"]["code"] == "DUPLICATE_BOOK"


async def test_duplicate_by_title_author(client: AsyncClient):
    book_no_key = {
        "title": "Zen and the Art of Motorcycle Maintenance",
        "author": "Robert M. Pirsig",
    }
    await client.post("/api/v1/books", json=book_no_key, headers=AUTH)

    # Same title+author (case-insensitive)
    resp = await client.post(
        "/api/v1/books",
        json={
            "title": "zen and the art of motorcycle maintenance",
            "author": "robert m. pirsig",
        },
        headers=AUTH,
    )
    assert resp.status_code == 409


async def test_different_books_allowed(client: AsyncClient):
    await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)

    resp = await client.post(
        "/api/v1/books",
        json={"title": "A Different Book", "author": "Another Author"},
        headers=AUTH,
    )
    assert resp.status_code == 201


# ─── Tag Normalization ────────────────────────────────────────────────


async def test_tags_normalized_on_create(client: AsyncClient):
    resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    tags = resp.json()["tags"]

    # "Philosophy" and "philosophy" deduplicated; "  craftsmanship  " stripped
    assert "philosophy" in tags
    assert "work" in tags
    assert "craftsmanship" in tags
    assert len(tags) == 3  # philosophy, work, craftsmanship (deduped)


async def test_tags_capped_at_20(client: AsyncClient):
    book = {
        "title": "Tag Heavy Book",
        "author": "Test Author",
        "tags": [f"tag{i}" for i in range(30)],
    }
    resp = await client.post("/api/v1/books", json=book, headers=AUTH)
    assert len(resp.json()["tags"]) == 20


async def test_tags_updated_via_patch(client: AsyncClient):
    create_resp = await client.post("/api/v1/books", json=SAMPLE_BOOK, headers=AUTH)
    book_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"tags": ["New Tag", "  new tag  ", "ANOTHER"]},
        headers=AUTH,
    )
    tags = resp.json()["tags"]
    assert "new tag" in tags
    assert "another" in tags
    assert len(tags) == 2  # "new tag" deduped


# ─── Search with Mocked APIs ─────────────────────────────────────────


async def test_search_books_mocked(client: AsyncClient):
    """Search endpoint with mocked Open Library returning enough results."""
    from app.services.openlibrary import OpenLibraryResult

    mock_results = [
        OpenLibraryResult(
            open_library_key=f"/works/OL{i}W",
            title=f"Book {i}",
            author=f"Author {i}",
            cover_url=None,
            subjects=["fiction"],
            page_count=200,
            first_publish_year=2020,
        )
        for i in range(5)
    ]

    with patch(
        "app.services.book_service.openlibrary.search_books",
        new_callable=AsyncMock,
        return_value=mock_results,
    ):
        resp = await client.get("/api/v1/books/search?q=test", headers=AUTH)

    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 5
    assert len(data["results"]) == 5
    assert data["results"][0]["title"] == "Book 0"


async def test_search_falls_back_to_google_books(client: AsyncClient):
    """When Open Library returns < 3 results, Google Books is queried."""
    from app.services.googlebooks import GoogleBooksResult
    from app.services.openlibrary import OpenLibraryResult

    ol_results = [
        OpenLibraryResult(
            open_library_key="/works/OL1W",
            title="OL Book",
            author="OL Author",
            cover_url=None,
            subjects=[],
            page_count=100,
            first_publish_year=2020,
        )
    ]
    gb_results = [
        GoogleBooksResult(
            google_books_id="gb1",
            title="GB Book",
            author="GB Author",
            cover_url=None,
            subjects=[],
            page_count=150,
            description="A google book",
        )
    ]

    with (
        patch(
            "app.services.book_service.openlibrary.search_books",
            new_callable=AsyncMock,
            return_value=ol_results,
        ),
        patch(
            "app.services.book_service.googlebooks.search_books",
            new_callable=AsyncMock,
            return_value=gb_results,
        ),
    ):
        resp = await client.get("/api/v1/books/search?q=test", headers=AUTH)

    data = resp.json()
    assert data["total"] == 2
    titles = [r["title"] for r in data["results"]]
    assert "OL Book" in titles
    assert "GB Book" in titles


async def test_search_deduplicates_across_sources(client: AsyncClient):
    """Same title+author from both sources should appear only once."""
    from app.services.googlebooks import GoogleBooksResult
    from app.services.openlibrary import OpenLibraryResult

    ol_results = [
        OpenLibraryResult(
            open_library_key="/works/OL1W",
            title="Same Book",
            author="Same Author",
            cover_url=None,
            subjects=[],
            page_count=100,
            first_publish_year=2020,
        )
    ]
    gb_results = [
        GoogleBooksResult(
            google_books_id="gb1",
            title="same book",
            author="same author",
            cover_url=None,
            subjects=[],
            page_count=100,
            description=None,
        )
    ]

    with (
        patch(
            "app.services.book_service.openlibrary.search_books",
            new_callable=AsyncMock,
            return_value=ol_results,
        ),
        patch(
            "app.services.book_service.googlebooks.search_books",
            new_callable=AsyncMock,
            return_value=gb_results,
        ),
    ):
        resp = await client.get("/api/v1/books/search?q=test", headers=AUTH)

    assert resp.json()["total"] == 1


# ─── Auth on All Endpoints ────────────────────────────────────────────


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/books"),
        ("POST", "/api/v1/books"),
        ("GET", "/api/v1/books/some-id"),
        ("PATCH", "/api/v1/books/some-id"),
        ("DELETE", "/api/v1/books/some-id"),
        ("GET", "/api/v1/books/search?q=test"),
    ],
)
async def test_endpoints_require_auth(client: AsyncClient, method: str, path: str):
    resp = await client.request(method, path)
    assert resp.status_code == 401


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/books"),
        ("GET", "/api/v1/books/search?q=test"),
    ],
)
async def test_endpoints_reject_bad_token(client: AsyncClient, method: str, path: str):
    resp = await client.request(method, path, headers={"Authorization": "Bearer wrong-token"})
    assert resp.status_code == 401


# ─── Validation ───────────────────────────────────────────────────────


async def test_create_book_missing_title(client: AsyncClient):
    resp = await client.post(
        "/api/v1/books",
        json={"author": "Someone"},
        headers=AUTH,
    )
    assert resp.status_code == 422


async def test_create_book_invalid_priority(client: AsyncClient):
    resp = await client.post(
        "/api/v1/books",
        json={"title": "Test", "author": "Author", "user_priority": 10},
        headers=AUTH,
    )
    assert resp.status_code == 422


async def test_update_book_invalid_status(client: AsyncClient):
    create_resp = await client.post(
        "/api/v1/books",
        json={"title": "Test", "author": "Author"},
        headers=AUTH,
    )
    book_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "invalid_status"},
        headers=AUTH,
    )
    assert resp.status_code == 422


async def test_search_requires_query(client: AsyncClient):
    resp = await client.get("/api/v1/books/search", headers=AUTH)
    assert resp.status_code == 422
