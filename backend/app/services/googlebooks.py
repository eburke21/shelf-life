from dataclasses import dataclass

import httpx

from app.config import settings

SEARCH_URL = "https://www.googleapis.com/books/v1/volumes"
TIMEOUT = 5.0


@dataclass
class GoogleBooksResult:
    google_books_id: str
    title: str
    author: str
    cover_url: str | None
    subjects: list[str]
    page_count: int | None
    description: str | None


async def search_books(query: str, limit: int = 5) -> list[GoogleBooksResult]:
    """Search Google Books API as a fallback source."""
    params: dict[str, str | int] = {"q": query, "maxResults": limit}
    if settings.google_books_api_key:
        params["key"] = settings.google_books_api_key

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(SEARCH_URL, params=params)
            response.raise_for_status()
            data = response.json()
    except (httpx.TimeoutException, httpx.HTTPStatusError):
        return []

    results: list[GoogleBooksResult] = []
    for item in data.get("items", []):
        volume = item.get("volumeInfo", {})
        authors = volume.get("authors", [])
        author = authors[0] if authors else "Unknown"

        # Extract cover image
        image_links = volume.get("imageLinks", {})
        cover_url = image_links.get("thumbnail")

        # Subjects/categories
        categories = volume.get("categories", [])
        subjects = [c.lower() for c in categories[:10]]

        results.append(
            GoogleBooksResult(
                google_books_id=item.get("id", ""),
                title=volume.get("title", ""),
                author=author,
                cover_url=cover_url,
                subjects=subjects,
                page_count=volume.get("pageCount"),
                description=volume.get("description"),
            )
        )

    return results
