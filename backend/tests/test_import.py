"""Integration tests for the CSV import endpoint."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.services.openlibrary import OpenLibraryResult

AUTH = {"Authorization": "Bearer dev-token"}
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _mock_ol_search(results_map: dict[str, list[OpenLibraryResult]] | None = None):
    """Create a mock for openlibrary.search_books that returns results based on query."""
    if results_map is None:
        results_map = {}

    async def _search(query: str, limit: int = 10) -> list[OpenLibraryResult]:
        for key, results in results_map.items():
            if key.lower() in query.lower():
                return results
        return []

    return _search


def _ol_result(
    key: str,
    title: str,
    author: str,
    cover: str | None = None,
) -> OpenLibraryResult:
    return OpenLibraryResult(
        open_library_key=key,
        title=title,
        author=author,
        cover_url=cover,
        subjects=["fiction", "test"],
        page_count=300,
        first_publish_year=2020,
    )


SAMPLE_OL_RESULTS = {
    "shop class": [_ol_result("/works/OL1W", "Shop Class as Soulcraft", "Matthew B. Crawford")],
    "zen and the art": [
        _ol_result("/works/OL2W", "Zen and the Art of Motorcycle Maintenance", "Robert M. Pirsig")
    ],
    "thinking": [_ol_result("/works/OL3W", "Thinking, Fast and Slow", "Daniel Kahneman")],
    "design of everyday": [
        _ol_result("/works/OL4W", "The Design of Everyday Things", "Don Norman")
    ],
    "midnight library": [_ol_result("/works/OL5W", "The Midnight Library", "Matt Haig")],
    "project hail mary": [_ol_result("/works/OL6W", "Project Hail Mary", "Andy Weir")],
}


# ─── Preview Mode ─────────────────────────────────────────────────────


async def test_preview_returns_matches(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        resp = await client.post(
            "/api/v1/books/import?preview=true",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["preview"] is True
    assert data["matched"] >= 1
    assert isinstance(data["matched_books"], list)


async def test_preview_does_not_write_to_db(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        await client.post(
            "/api/v1/books/import?preview=true",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    # Verify no books in DB
    resp = await client.get("/api/v1/books", headers=AUTH)
    assert resp.json()["total"] == 0


# ─── Execute Mode ─────────────────────────────────────────────────────


async def test_execute_writes_books(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        resp = await client.post(
            "/api/v1/books/import?preview=false",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["preview"] is False
    assert data["imported"] >= 1

    # Verify books actually in DB
    shelf = await client.get("/api/v1/books", headers=AUTH)
    assert shelf.json()["total"] == data["imported"]


async def test_execute_creates_tags(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        await client.post(
            "/api/v1/books/import?preview=false",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    # Get the first book and check it has tags
    shelf = await client.get("/api/v1/books", headers=AUTH)
    books = shelf.json()["books"]
    matched_books = [b for b in books if b.get("open_library_key")]
    if matched_books:
        assert len(matched_books[0]["tags"]) > 0


# ─── Duplicate Detection ──────────────────────────────────────────────


async def test_reimport_detects_duplicates(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        # First import
        resp1 = await client.post(
            "/api/v1/books/import?preview=false",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )
        first_imported = resp1.json()["imported"]
        assert first_imported >= 1

        # Second import — same file
        resp2 = await client.post(
            "/api/v1/books/import?preview=false",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    data2 = resp2.json()
    assert data2["imported"] == 0
    assert data2["skipped_duplicates"] == first_imported


async def test_preview_detects_duplicates(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        # First, actually import
        await client.post(
            "/api/v1/books/import?preview=false",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

        # Preview same file — should show all as duplicates
        resp = await client.post(
            "/api/v1/books/import?preview=true",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    data = resp.json()
    assert data["matched"] == 0
    assert data["skipped_duplicates"] >= 1


# ─── Edge Cases ────────────────────────────────────────────────────────


async def test_empty_csv_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/v1/books/import?preview=true",
        files={"file": ("empty.csv", b"", "text/csv")},
        headers=AUTH,
    )
    assert resp.status_code == 400


async def test_invalid_csv_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/v1/books/import?preview=true",
        files={"file": ("bad.csv", b"Name,Writer\nFoo,Bar\n", "text/csv")},
        headers=AUTH,
    )
    assert resp.status_code == 400


async def test_non_csv_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/v1/books/import?preview=true",
        files={"file": ("data.json", b'{"key": "value"}', "application/json")},
        headers=AUTH,
    )
    assert resp.status_code == 400


async def test_csv_with_no_to_read_books(client: AsyncClient):
    csv = b"Title,Author,Exclusive Shelf\nDune,Frank Herbert,read\n"
    resp = await client.post(
        "/api/v1/books/import?preview=true",
        files={"file": ("books.csv", csv, "text/csv")},
        headers=AUTH,
    )
    assert resp.status_code == 400
    assert "No importable books" in resp.json()["detail"]


async def test_csv_with_bom(client: AsyncClient):
    csv_content = FIXTURES_DIR / "goodreads_sample.csv"
    bom_content = b"\xef\xbb\xbf" + csv_content.read_bytes()

    with patch(
        "app.services.import_service.openlibrary.search_books",
        new=_mock_ol_search(SAMPLE_OL_RESULTS),
    ):
        resp = await client.post(
            "/api/v1/books/import?preview=true",
            files={"file": ("books.csv", bom_content, "text/csv")},
            headers=AUTH,
        )

    assert resp.status_code == 200
    assert resp.json()["matched"] >= 1


async def test_unmatched_books_listed(client: AsyncClient):
    """Books not found in Open Library should appear in unmatched_titles."""
    with patch(
        "app.services.import_service.openlibrary.search_books",
        new_callable=AsyncMock,
        return_value=[],  # No OL results for anything
    ):
        csv_content = FIXTURES_DIR / "goodreads_sample.csv"
        resp = await client.post(
            "/api/v1/books/import?preview=true",
            files={"file": ("books.csv", csv_content.read_bytes(), "text/csv")},
            headers=AUTH,
        )

    data = resp.json()
    assert data["matched"] == 0
    assert data["unmatched"] == 7  # All 7 to-read books unmatched
    assert len(data["unmatched_titles"]) == 7


# ─── Auth ──────────────────────────────────────────────────────────────


async def test_import_requires_auth(client: AsyncClient):
    csv = b"Title,Author\nBook,Author\n"
    resp = await client.post(
        "/api/v1/books/import?preview=true",
        files={"file": ("books.csv", csv, "text/csv")},
    )
    assert resp.status_code == 401
