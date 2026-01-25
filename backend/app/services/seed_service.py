"""Seed data for populating an empty shelf with sample books."""

from app.models.book import BookCreate
from app.services import book_service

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
        except ValueError:
            # Duplicate — skip silently
            pass
    return added
