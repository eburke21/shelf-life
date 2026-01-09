from unittest.mock import AsyncMock, patch

import httpx

from app.services.googlebooks import search_books


def _mock_response(status_code: int, json_data: dict) -> httpx.Response:
    request = httpx.Request("GET", "https://test.example.com")
    return httpx.Response(status_code, json=json_data, request=request)


MOCK_GOOGLE_RESPONSE = {
    "items": [
        {
            "id": "abc123",
            "volumeInfo": {
                "title": "Shop Class as Soulcraft",
                "authors": ["Matthew B. Crawford"],
                "categories": ["Philosophy", "Self-Help"],
                "pageCount": 246,
                "description": "An inquiry into the value of work.",
                "imageLinks": {"thumbnail": "https://books.google.com/thumb.jpg"},
            },
        }
    ]
}


async def test_search_returns_results():
    mock_response = _mock_response(200, MOCK_GOOGLE_RESPONSE)

    with patch("app.services.googlebooks.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("Shop Class")

    assert len(results) == 1
    assert results[0].google_books_id == "abc123"
    assert results[0].title == "Shop Class as Soulcraft"
    assert results[0].author == "Matthew B. Crawford"
    assert results[0].cover_url == "https://books.google.com/thumb.jpg"
    assert "philosophy" in results[0].subjects
    assert results[0].page_count == 246


async def test_search_handles_timeout():
    with patch("app.services.googlebooks.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.TimeoutException("timeout")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("anything")

    assert results == []


async def test_search_handles_empty_response():
    mock_response = _mock_response(200, {"totalItems": 0})

    with patch("app.services.googlebooks.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_class.return_value = mock_client

        results = await search_books("nonexistent book xyz")

    assert results == []
