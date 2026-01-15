"""Goodreads CSV export parser."""

import csv
import io

from pydantic import BaseModel


class GoodreadsRow(BaseModel):
    title: str
    author: str
    rating: int | None = None
    date_added: str | None = None
    page_count: int | None = None
    shelves: list[str] = []


REQUIRED_COLUMNS = {"Title", "Author"}
GOODREADS_COLUMNS = {
    "Title",
    "Author",
    "Author l-f",
    "My Rating",
    "Bookshelves",
    "Exclusive Shelf",
    "Date Added",
    "Number of Pages",
}


def parse_goodreads_csv(
    file_content: bytes,
    shelf_filter: str = "to-read",
) -> list[GoodreadsRow]:
    """Parse a Goodreads CSV export and return rows for the specified shelf.

    Args:
        file_content: Raw CSV bytes (handles UTF-8 BOM).
        shelf_filter: Only include rows where Exclusive Shelf matches this value.
            Pass empty string to include all rows.

    Returns:
        List of parsed rows matching the shelf filter.

    Raises:
        ValueError: If the CSV is missing required columns or cannot be parsed.
    """
    # Decode with BOM handling
    text = file_content.decode("utf-8-sig")

    if not text.strip():
        raise ValueError("CSV file is empty")

    reader = csv.DictReader(io.StringIO(text))

    if reader.fieldnames is None:
        raise ValueError("CSV file has no header row")

    headers = set(reader.fieldnames)
    missing = REQUIRED_COLUMNS - headers
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    has_shelf_column = "Exclusive Shelf" in headers

    rows: list[GoodreadsRow] = []
    for row in reader:
        title = row.get("Title", "").strip()
        author = row.get("Author", "").strip()

        if not title or not author:
            continue

        # Filter by shelf
        if shelf_filter and has_shelf_column:
            exclusive_shelf = row.get("Exclusive Shelf", "").strip()
            if exclusive_shelf != shelf_filter:
                continue

        # Parse optional fields
        rating = _parse_int(row.get("My Rating"))
        if rating == 0:
            rating = None  # Goodreads uses 0 for "not rated"

        page_count = _parse_int(row.get("Number of Pages"))
        date_added = row.get("Date Added", "").strip() or None

        shelves_raw = row.get("Bookshelves", "").strip()
        shelves = [s.strip() for s in shelves_raw.split(",") if s.strip()] if shelves_raw else []

        rows.append(
            GoodreadsRow(
                title=title,
                author=author,
                rating=rating,
                date_added=date_added,
                page_count=page_count,
                shelves=shelves,
            )
        )

    return rows


def _parse_int(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None
