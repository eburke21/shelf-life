import uuid
from datetime import UTC, datetime
from typing import Any

from app.database import get_db, transaction
from app.models.book import (
    BookCreate,
    BookResponse,
    BookSearchResult,
    BookStatus,
    BookUpdate,
    SearchResponse,
)
from app.services import googlebooks, openlibrary
from app.services.interaction_service import log_interaction

MAX_TAGS_PER_BOOK = 20


class DuplicateBookError(Exception):
    """Raised when a book already exists on the shelf (by external key or title+author)."""


def _normalize_tags(tags: list[str]) -> list[str]:
    """Lowercase, strip, deduplicate, cap at MAX_TAGS_PER_BOOK."""
    seen: set[str] = set()
    normalized: list[str] = []
    for tag in tags:
        t = tag.strip().lower()
        if t and t not in seen:
            seen.add(t)
            normalized.append(t)
        if len(normalized) >= MAX_TAGS_PER_BOOK:
            break
    return normalized


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


async def search_books(query: str, limit: int = 10) -> SearchResponse:
    """Search Open Library, fall back to Google Books if < 3 results."""
    ol_results = await openlibrary.search_books(query, limit=limit)

    results: list[BookSearchResult] = [
        BookSearchResult(
            open_library_key=r.open_library_key,
            title=r.title,
            author=r.author,
            cover_url=r.cover_url,
            subjects=r.subjects,
            page_count=r.page_count,
            first_publish_year=r.first_publish_year,
        )
        for r in ol_results
    ]

    if len(results) < 3:
        gb_results = await googlebooks.search_books(query, limit=5)
        # Deduplicate by title+author (case-insensitive)
        existing = {(r.title.lower(), r.author.lower()) for r in results}
        for r in gb_results:
            if (r.title.lower(), r.author.lower()) not in existing:
                existing.add((r.title.lower(), r.author.lower()))
                results.append(
                    BookSearchResult(
                        google_books_id=r.google_books_id,
                        title=r.title,
                        author=r.author,
                        cover_url=r.cover_url,
                        subjects=r.subjects,
                        page_count=r.page_count,
                        description=r.description,
                    )
                )

    return SearchResponse(results=results, total=len(results))


async def create_book(book: BookCreate) -> BookResponse:
    """Create a new book on the shelf. Raises DuplicateBookError on duplicate."""
    db = await get_db()

    # Check for duplicates
    if book.open_library_key:
        cursor = await db.execute(
            "SELECT id FROM books WHERE open_library_key = ?", (book.open_library_key,)
        )
        if await cursor.fetchone():
            raise DuplicateBookError

    cursor = await db.execute(
        "SELECT id FROM books WHERE lower(title) = lower(?) AND lower(author) = lower(?)",
        (book.title, book.author),
    )
    if await cursor.fetchone():
        raise DuplicateBookError

    book_id = str(uuid.uuid4())
    now = _now_iso()
    tags = _normalize_tags(book.tags)

    await db.execute(
        """INSERT INTO books
        (id, title, author, cover_url, description, page_count,
         open_library_key, google_books_id, user_priority, status,
         added_at, last_interacted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'want_to_read', ?, ?)""",
        (
            book_id,
            book.title,
            book.author,
            book.cover_url,
            book.description,
            book.page_count,
            book.open_library_key,
            book.google_books_id,
            book.user_priority,
            now,
            now,
        ),
    )

    # Insert tags with explicit position so primary genre (position=0) is deterministic
    for position, tag in enumerate(tags):
        await db.execute(
            "INSERT OR IGNORE INTO book_tags (id, book_id, tag, position, source) "
            "VALUES (?, ?, ?, ?, 'api')",
            (str(uuid.uuid4()), book_id, tag, position),
        )

    await db.commit()

    return BookResponse(
        id=book_id,
        title=book.title,
        author=book.author,
        cover_url=book.cover_url,
        description=book.description,
        page_count=book.page_count,
        open_library_key=book.open_library_key,
        google_books_id=book.google_books_id,
        user_priority=book.user_priority,
        status=BookStatus.WANT_TO_READ,
        added_at=now,
        last_interacted_at=now,
        tags=tags,
    )


async def get_books(status: str | None = None) -> list[BookResponse]:
    """Get all books, optionally filtered by status. Sorted by added_at DESC.

    Single LEFT JOIN query (no N+1) — collects rows then groups tags in memory.
    """
    db = await get_db()

    base_sql = """
        SELECT b.*, bt.tag, bt.position
        FROM books b
        LEFT JOIN book_tags bt ON bt.book_id = b.id
    """
    if status:
        cursor = await db.execute(
            base_sql + " WHERE b.status = ? ORDER BY b.added_at DESC, bt.position ASC",
            (status,),
        )
    else:
        cursor = await db.execute(base_sql + " ORDER BY b.added_at DESC, bt.position ASC")

    rows = await cursor.fetchall()

    # Group tags by book_id while preserving (a) book ordering by added_at DESC
    # and (b) tag ordering by position ASC. dict insertion order is stable in Py3.7+.
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        book_id = row["id"]
        if book_id not in grouped:
            grouped[book_id] = {"row": row, "tags": []}
        if row["tag"] is not None:  # LEFT JOIN can produce NULL tags
            grouped[book_id]["tags"].append(row["tag"])

    return [_row_to_response(g["row"], g["tags"]) for g in grouped.values()]


async def get_book_status(book_id: str) -> str | None:
    """Get a book's current status without logging an interaction."""
    db = await get_db()
    cursor = await db.execute("SELECT status FROM books WHERE id = ?", (book_id,))
    row = await cursor.fetchone()
    return row["status"] if row else None


async def get_book(book_id: str, log_view: bool = True) -> BookResponse | None:
    """Get a single book by ID.

    By default logs a "view" interaction (used for recency/analytics).
    Pass log_view=False for internal reads that aren't user navigation
    (e.g. explanation refresh) to avoid polluting interaction data.
    """
    db = await get_db()
    cursor = await db.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    row = await cursor.fetchone()

    if row is None:
        return None

    if log_view:
        await log_interaction(book_id, "view")
    tags = await _get_tags_for_book(book_id)
    return _row_to_response(row, tags)


async def update_book(book_id: str, update: BookUpdate) -> BookResponse | None:
    """Partially update a book. Logs interaction on status change.

    Wraps the multi-statement write (UPDATE books + DELETE/INSERT tags)
    in a single transaction so a failure mid-tag-replace doesn't leave
    a book with half its tags.
    """
    db = await get_db()
    cursor = await db.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    row = await cursor.fetchone()

    if row is None:
        return None

    now = _now_iso()
    old_status = row["status"]

    async with transaction() as tdb:
        updates: list[str] = ["last_interacted_at = ?", "updated_at = ?"]
        params: list[str | int] = [now, now]

        if update.status is not None:
            updates.append("status = ?")
            params.append(update.status.value)
            if update.status == "finished":
                updates.append("finished_at = ?")
                params.append(now)

        if update.user_priority is not None:
            updates.append("user_priority = ?")
            params.append(update.user_priority)

        params.append(book_id)
        await tdb.execute(f"UPDATE books SET {', '.join(updates)} WHERE id = ?", params)

        # Tag updates — full replacement, position assigned by insertion order
        if update.tags is not None:
            new_tags = _normalize_tags(update.tags)
            await tdb.execute("DELETE FROM book_tags WHERE book_id = ?", (book_id,))
            for position, tag in enumerate(new_tags):
                await tdb.execute(
                    "INSERT INTO book_tags (id, book_id, tag, position, source) "
                    "VALUES (?, ?, ?, ?, 'user')",
                    (str(uuid.uuid4()), book_id, tag, position),
                )

    # Log interaction based on status change
    if update.status is not None and update.status.value != old_status:
        if old_status == "want_to_read" and update.status == "reading":
            await log_interaction(book_id, "start_reading")
        elif update.status == "finished":
            await log_interaction(book_id, "finish")
        else:
            await log_interaction(book_id, "status_change")

    # Refetch
    cursor = await db.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    row = await cursor.fetchone()
    tags = await _get_tags_for_book(book_id)
    return _row_to_response(row, tags)


async def delete_book(book_id: str) -> bool:
    """Delete a book and cascade to tags, interactions, explanations."""
    db = await get_db()
    cursor = await db.execute("SELECT id FROM books WHERE id = ?", (book_id,))
    if await cursor.fetchone() is None:
        return False

    await db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    await db.commit()
    return True


async def get_recent_finished_genres(limit: int = 5) -> list[str]:
    """Get primary genre (position=0 tag) of recently finished books.

    Single JOIN query: pulls each book's primary tag in one shot rather than
    issuing one tag query per book.
    """
    db = await get_db()
    cursor = await db.execute(
        """SELECT bt.tag
        FROM books b
        JOIN book_tags bt ON bt.book_id = b.id AND bt.position = 0
        WHERE b.status = 'finished'
        ORDER BY b.finished_at DESC
        LIMIT ?""",
        (limit,),
    )
    rows = await cursor.fetchall()
    return [row["tag"].lower() for row in rows]


async def get_ranked_book(book_id: str) -> object:
    """Get a single book with its current ranking score.

    Runs the ranking engine over the full shelf, then extracts the matching
    entry. Cheaper than the frontend re-fetching the entire ranked shelf to
    pull one book — keeps all the ranking logic on the backend.

    Returns a `RankedBookResponse | None` (typed as `object` to avoid the
    same circular-import issue as get_ranked_shelf).
    """
    from app.models.ranking import RankedShelfResponse

    shelf = await get_ranked_shelf()
    if isinstance(shelf, RankedShelfResponse):
        for ranked in shelf.books:
            if ranked.id == book_id:
                return ranked
    return None


async def get_ranked_shelf(
    status: str | None = None,
) -> object:
    """Get shelf with ranking scores applied based on latest mood."""
    from app.models.mood import MoodVector
    from app.models.ranking import (
        MoodContext,
        RankedBookResponse,
        RankedShelfResponse,
    )
    from app.services import ranking_config_service
    from app.services.mood_service import get_latest_mood
    from app.services.ranking_engine import BookForRanking, rank_shelf

    books = await get_books(status=status)
    latest_mood = await get_latest_mood()

    if not latest_mood:
        ranked_books = [RankedBookResponse(**book.model_dump()) for book in books]
        return RankedShelfResponse(books=ranked_books, total=len(ranked_books))

    config = await ranking_config_service.get_config()
    recent_genres = await get_recent_finished_genres()

    books_for_ranking = [
        BookForRanking(
            id=b.id,
            title=b.title,
            author=b.author,
            cover_url=b.cover_url,
            description=b.description,
            page_count=b.page_count,
            open_library_key=b.open_library_key,
            google_books_id=b.google_books_id,
            user_priority=b.user_priority,
            status=b.status,
            added_at=b.added_at,
            last_interacted_at=b.last_interacted_at,
            finished_at=b.finished_at,
            tags=b.tags,
        )
        for b in books
    ]

    mood_vector = MoodVector(
        energy=latest_mood.energy,
        valence=latest_mood.valence,
        cognitive_load=latest_mood.cognitive_load,
        preferred_tags=latest_mood.preferred_tags,
        summary=latest_mood.summary,
    )

    ranked = rank_shelf(books_for_ranking, mood_vector, config, recent_genres)

    # Look up cached explanations for this mood session
    from app.services.explanation_service import get_cached_explanations

    book_ids = [rb.id for rb in ranked]
    cached = await get_cached_explanations(book_ids, latest_mood.id)

    ranked_books = [
        RankedBookResponse(
            id=rb.id,
            title=rb.title,
            author=rb.author,
            cover_url=rb.cover_url,
            description=rb.description,
            page_count=rb.page_count,
            open_library_key=rb.open_library_key,
            google_books_id=rb.google_books_id,
            user_priority=rb.user_priority,
            status=rb.status,
            added_at=rb.added_at,
            last_interacted_at=rb.last_interacted_at,
            finished_at=rb.finished_at,
            tags=rb.tags,
            rank=rb.rank,
            final_score=rb.final_score,
            score_breakdown=rb.score_breakdown,
            weighted_breakdown=rb.weighted_breakdown,
            top_factor=rb.top_factor,
            explanation=cached[rb.id].explanation if rb.id in cached else None,
        )
        for rb in ranked
    ]

    mood_context = MoodContext(
        last_mood=latest_mood.emoji,
        mood_summary=latest_mood.summary,
        checked_in_at=latest_mood.created_at,
    )

    return RankedShelfResponse(
        books=ranked_books,
        total=len(ranked_books),
        mood_context=mood_context,
    )


async def _get_tags_for_book(book_id: str) -> list[str]:
    db = await get_db()
    cursor = await db.execute(
        "SELECT tag FROM book_tags WHERE book_id = ? ORDER BY position ASC",
        (book_id,),
    )
    rows = await cursor.fetchall()
    return [row["tag"] for row in rows]


def _row_to_response(row: Any, tags: list[str]) -> BookResponse:
    return BookResponse(
        id=row["id"],
        title=row["title"],
        author=row["author"],
        cover_url=row["cover_url"],
        description=row["description"],
        page_count=row["page_count"],
        open_library_key=row["open_library_key"],
        google_books_id=row["google_books_id"],
        user_priority=row["user_priority"],
        status=row["status"],
        added_at=row["added_at"],
        last_interacted_at=row["last_interacted_at"],
        finished_at=row["finished_at"],
        tags=tags,
    )
