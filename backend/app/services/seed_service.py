"""Seed data for populating an empty shelf with sample books."""

import logging

from app.database import get_db
from app.models.book import BookCreate
from app.services import book_service

logger = logging.getLogger(__name__)

SEED_BOOKS: list[BookCreate] = [
    # Classic novels
    BookCreate(
        title="Crime and Punishment",
        author="Fyodor Dostoevsky",
        page_count=671,
        tags=["classic", "fiction", "russian literature", "psychological"],
    ),
    BookCreate(
        title="Pride and Prejudice",
        author="Jane Austen",
        page_count=279,
        tags=["classic", "fiction", "romance", "british literature"],
    ),
    BookCreate(
        title="1984",
        author="George Orwell",
        page_count=328,
        tags=["classic", "fiction", "dystopian", "political"],
    ),
    BookCreate(
        title="To Kill a Mockingbird",
        author="Harper Lee",
        page_count=281,
        tags=["classic", "fiction", "american literature", "social justice"],
    ),
    BookCreate(
        title="The Great Gatsby",
        author="F. Scott Fitzgerald",
        page_count=180,
        tags=["classic", "fiction", "american literature"],
    ),
    # Philosophy
    BookCreate(
        title="Meditations",
        author="Marcus Aurelius",
        page_count=256,
        tags=["philosophy", "stoicism", "classic", "self-improvement"],
    ),
    BookCreate(
        title="The Republic",
        author="Plato",
        page_count=416,
        tags=["philosophy", "classic", "political philosophy"],
    ),
    BookCreate(
        title="Beyond Good and Evil",
        author="Friedrich Nietzsche",
        page_count=240,
        tags=["philosophy", "classic", "ethics"],
    ),
    BookCreate(
        title="The Stranger",
        author="Albert Camus",
        page_count=123,
        tags=["philosophy", "fiction", "existentialism", "classic"],
    ),
    BookCreate(
        title="Zen and the Art of Motorcycle Maintenance",
        author="Robert M. Pirsig",
        page_count=418,
        tags=["philosophy", "fiction", "classic"],
    ),
    # Cognitive science
    BookCreate(
        title="Thinking, Fast and Slow",
        author="Daniel Kahneman",
        page_count=499,
        tags=["cognitive science", "psychology", "nonfiction", "behavioral economics"],
    ),
    BookCreate(
        title="Godel, Escher, Bach",
        author="Douglas Hofstadter",
        page_count=777,
        tags=["cognitive science", "mathematics", "nonfiction", "philosophy"],
    ),
    BookCreate(
        title="The Man Who Mistook His Wife for a Hat",
        author="Oliver Sacks",
        page_count=233,
        tags=["cognitive science", "neuroscience", "nonfiction", "medical"],
    ),
    BookCreate(
        title="Stumbling on Happiness",
        author="Daniel Gilbert",
        page_count=336,
        tags=["cognitive science", "psychology", "nonfiction", "happiness"],
    ),
    BookCreate(
        title="Consciousness Explained",
        author="Daniel Dennett",
        page_count=511,
        tags=["cognitive science", "philosophy", "nonfiction", "consciousness"],
    ),
]


async def seed_library() -> int:
    """Insert seed books, skipping duplicates. Returns count of books added."""
    added = 0
    for book in SEED_BOOKS:
        try:
            await book_service.create_book(book)
            added += 1
        except book_service.DuplicateBookError:
            continue
    return added


async def seed_if_empty() -> int:
    """Seed the library only when the books table is empty.

    Safe to call on every startup: runs once on a fresh deploy, no-ops thereafter.
    """
    db = await get_db()
    cursor = await db.execute("SELECT COUNT(*) FROM books")
    row = await cursor.fetchone()
    count = row[0] if row else 0
    if count > 0:
        return 0
    added = await seed_library()
    logger.info("Auto-seeded empty shelf with %d books", added)
    return added


if __name__ == "__main__":
    import asyncio

    from app.database import close_db, init_db

    async def _main() -> None:
        await init_db()
        added = await seed_library()
        print(f"Seeded {added} books (duplicates skipped)")
        await close_db()

    asyncio.run(_main())
