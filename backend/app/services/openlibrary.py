from dataclasses import dataclass

import httpx

SEARCH_URL = "https://openlibrary.org/search.json"
WORKS_URL = "https://openlibrary.org"
COVERS_URL = "https://covers.openlibrary.org/b/id"

TIMEOUT = 5.0
BATCH_DELAY = 0.1  # 100ms between batch calls (polite rate limiting)


@dataclass
class OpenLibraryResult:
    open_library_key: str
    title: str
    author: str
    cover_url: str | None
    subjects: list[str]
    page_count: int | None
    first_publish_year: int | None


def get_cover_url(cover_id: int | None, size: str = "M") -> str | None:
    if cover_id is None:
        return None
    return f"{COVERS_URL}/{cover_id}-{size}.jpg"


async def search_books(query: str, limit: int = 10) -> list[OpenLibraryResult]:
    """Search Open Library for books matching the query."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                SEARCH_URL,
                params={
                    "q": query,
                    "limit": limit,
                    "fields": "key,title,author_name,cover_i,subject,"
                    "number_of_pages_median,first_publish_year",
                },
            )
            response.raise_for_status()
            data = response.json()
    except (httpx.TimeoutException, httpx.HTTPStatusError):
        return []

    results: list[OpenLibraryResult] = []
    seen_keys: set[str] = set()

    for doc in data.get("docs", []):
        key = doc.get("key", "")
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)

        authors = doc.get("author_name", [])
        author = authors[0] if authors else "Unknown"
        subjects_raw = doc.get("subject", [])
        # Take first 10 subjects, lowercase
        subjects = [s.lower() for s in subjects_raw[:10]]

        results.append(
            OpenLibraryResult(
                open_library_key=key,
                title=doc.get("title", ""),
                author=author,
                cover_url=get_cover_url(doc.get("cover_i")),
                subjects=subjects,
                page_count=doc.get("number_of_pages_median"),
                first_publish_year=doc.get("first_publish_year"),
            )
        )

    return results


async def get_work_details(work_key: str) -> dict:
    """Fetch detailed info for a specific work (description, subjects)."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(f"{WORKS_URL}{work_key}.json")
            response.raise_for_status()
            data = response.json()
    except (httpx.TimeoutException, httpx.HTTPStatusError):
        return {}

    description = data.get("description", "")
    if isinstance(description, dict):
        description = description.get("value", "")

    subjects_raw = data.get("subjects", [])
    subjects = [s.lower() for s in subjects_raw[:10]]

    return {
        "description": description,
        "subjects": subjects,
    }
