"""Tests for seed_service — library seeding and idempotent auto-seed."""

from app.database import get_db
from app.services.seed_service import SEED_BOOKS, seed_if_empty, seed_library


async def test_seed_library_inserts_all_books():
    added = await seed_library()
    assert added == len(SEED_BOOKS)

    db = await get_db()
    cursor = await db.execute("SELECT COUNT(*) FROM books")
    (count,) = await cursor.fetchone()
    assert count == len(SEED_BOOKS)


async def test_seed_library_skips_duplicates():
    first = await seed_library()
    second = await seed_library()
    assert first == len(SEED_BOOKS)
    assert second == 0


async def test_seed_if_empty_seeds_when_empty():
    added = await seed_if_empty()
    assert added == len(SEED_BOOKS)


async def test_seed_if_empty_noops_when_populated():
    await seed_library()
    added = await seed_if_empty()
    assert added == 0
