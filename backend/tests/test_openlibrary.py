from unittest.mock import AsyncMock, patch

import httpx

from app.services.openlibrary import get_cover_url, search_books


def _mock_response(status_code: int, json_data: dict) -> httpx.Response:
    request = httpx.Request("GET", "https://test.example.com")
    return httpx.Response(status_code, json=json_data, request=request)


MOCK_SEARCH_RESPONSE = {
    "docs": [
        {
            "key": "/works/OL45883W",
            "title": "Shop Class as Soulcraft",
            "author_name": ["Matthew B. Crawford"],
            "cover_i": 6925065,
            "subject": ["Philosophy", "Craftsmanship", "Work", "Manual Work"],
            "number_of_pages_median": 246,
            "first_publish_year": 2009,
        },
        {
            "key": "/works/OL123456W",
            "title": "Another Book",
            "author_name": ["Jane Doe"],
            "subject": ["Fiction"],
            "number_of_pages_median": None,
            "first_publish_year": 2020,
        },
    ]
}


async def test_search_books_returns_results():
    mock_response = _mock_response(200, MOCK_SEARCH_RESPONSE)

    with patch("app.services.openlibrary.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("Shop Class")

    assert len(results) == 2
    assert results[0].open_library_key == "/works/OL45883W"
    assert results[0].title == "Shop Class as Soulcraft"
    assert results[0].author == "Matthew B. Crawford"
    assert results[0].cover_url is not None
    assert "philosophy" in results[0].subjects
    assert results[0].page_count == 246
    assert results[0].first_publish_year == 2009


async def test_search_books_deduplicates():
    duped = {
        "docs": [
            {"key": "/works/OL1", "title": "Book A", "author_name": ["A"]},
            {"key": "/works/OL1", "title": "Book A", "author_name": ["A"]},
        ]
    }
    mock_response = _mock_response(200, duped)

    with patch("app.services.openlibrary.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("Book A")

    assert len(results) == 1


async def test_search_books_handles_timeout():
    with patch("app.services.openlibrary.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.TimeoutException("timeout")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("anything")

    assert results == []


async def test_search_books_missing_cover():
    data = {"docs": [{"key": "/works/OL1", "title": "No Cover", "author_name": ["X"]}]}
    mock_response = _mock_response(200, data)

    with patch("app.services.openlibrary.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("No Cover")

    assert len(results) == 1
    assert results[0].cover_url is None


def test_get_cover_url():
    assert get_cover_url(6925065) == "https://covers.openlibrary.org/b/id/6925065-M.jpg"
    assert get_cover_url(6925065, "L") == "https://covers.openlibrary.org/b/id/6925065-L.jpg"
    assert get_cover_url(None) is None
