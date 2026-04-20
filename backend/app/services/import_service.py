"""CSV import service — matches Goodreads rows against Open Library, bulk inserts."""

import asyncio
import uuid
from datetime import UTC, datetime
from difflib import SequenceMatcher
from typing import Any

from app.database import get_db
from app.models.import_models import ImportPreview, ImportResult, MatchedBook
from app.services import openlibrary
from app.utils.csv_parser import GoodreadsRow

MATCH_THRESHOLD = 0.7
RATE_LIMIT_DELAY = 0.1  # 100ms between Open Library calls


async def _match_book(row: GoodreadsRow) -> MatchedBook | None:
    """Search Open Library for a book matching this row. Returns None if no good match."""
    query = f"{row.title} {row.author}"
    results = await openlibrary.search_books(query, limit=3)

    for result in results:
        ratio = SequenceMatcher(None, row.title.lower(), result.title.lower()).ratio()
        if ratio >= MATCH_THRESHOLD:
            return MatchedBook(
                title=result.title,
                author=result.author,
                open_library_key=result.open_library_key,
                cover_url=result.cover_url,
                subjects=result.subjects,
                page_count=result.page_count or row.page_count,
            )

    return None


async def _is_duplicate(title: str, author: str, open_library_key: str | None) -> bool:
    """Check if a book already exists on the shelf."""
    db = await get_db()

    if open_library_key:
        cursor = await db.execute(
            "SELECT id FROM books WHERE open_library_key = ?", (open_library_key,)
        )
        if await cursor.fetchone():
            return True

    cursor = await db.execute(
        "SELECT id FROM books WHERE lower(title) = lower(?) AND lower(author) = lower(?)",
        (title, author),
    )
    return await cursor.fetchone() is not None


async def preview_import(rows: list[GoodreadsRow]) -> ImportPreview:
    """Match rows against Open Library without writing to DB."""
    matched_books: list[MatchedBook] = []
    unmatched_titles: list[str] = []
    skipped_duplicates = 0

    for i, row in enumerate(rows):
        if i > 0:
            await asyncio.sleep(RATE_LIMIT_DELAY)

        match = await _match_book(row)

        if match is None:
            # No match — import with CSV data only
            is_dup = await _is_duplicate(row.title, row.author, None)
            if is_dup:
                skipped_duplicates += 1
            else:
                unmatched_titles.append(row.title)
            continue

        is_dup = await _is_duplicate(match.title, match.author, match.open_library_key)
        if is_dup:
            skipped_duplicates += 1
        else:
            matched_books.append(match)

    return ImportPreview(
        matched=len(matched_books),
        skipped_duplicates=skipped_duplicates,
        unmatched=len(unmatched_titles),
        unmatched_titles=unmatched_titles,
        matched_books=matched_books,
    )


async def execute_import(rows: list[GoodreadsRow]) -> ImportResult:
    """Match rows against Open Library and bulk insert into the database."""
    db = await get_db()
    imported = 0
    skipped_duplicates = 0
    unmatched_titles: list[str] = []

    for i, row in enumerate(rows):
        if i > 0:
            await asyncio.sleep(RATE_LIMIT_DELAY)

        match = await _match_book(row)

        if match is None:
            # No OL match — import with CSV metadata only
            is_dup = await _is_duplicate(row.title, row.author, None)
            if is_dup:
                skipped_duplicates += 1
            else:
                await _insert_book(
                    db,
                    title=row.title,
                    author=row.author,
                    open_library_key=None,
                    cover_url=None,
                    page_count=row.page_count,
                    tags=[],
                )
                imported += 1
                unmatched_titles.append(row.title)
            continue

        is_dup = await _is_duplicate(match.title, match.author, match.open_library_key)
        if is_dup:
            skipped_duplicates += 1
        else:
            await _insert_book(
                db,
                title=match.title,
                author=match.author,
                open_library_key=match.open_library_key,
                cover_url=match.cover_url,
                page_count=match.page_count,
                tags=match.subjects[:20],
            )
            imported += 1

    await db.commit()

    return ImportResult(
        imported=imported,
        skipped_duplicates=skipped_duplicates,
        unmatched=len(unmatched_titles),
        unmatched_titles=unmatched_titles,
    )


async def _insert_book(
    db: Any,
    *,
    title: str,
    author: str,
    open_library_key: str | None,
    cover_url: str | None,
    page_count: int | None,
    tags: list[str],
) -> str:
    """Insert a single book and its tags. Returns the book ID."""
    book_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()

    await db.execute(
        """INSERT INTO books
        (id, title, author, cover_url, page_count, open_library_key,
         user_priority, status, added_at, last_interacted_at)
        VALUES (?, ?, ?, ?, ?, ?, 3, 'want_to_read', ?, ?)""",
        (book_id, title, author, cover_url, page_count, open_library_key, now, now),
    )

    for position, tag in enumerate(tags):
        await db.execute(
            "INSERT OR IGNORE INTO book_tags (id, book_id, tag, position, source) "
            "VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), book_id, tag.strip().lower(), position, "import"),
        )

    return book_id
