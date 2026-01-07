import aiosqlite
import pytest

from app.database import _configure_connection, init_db

EXPECTED_TABLES = [
    "books",
    "book_tags",
    "mood_logs",
    "explanations",
    "interactions",
    "streaks",
    "milestones",
    "ranking_config",
]


@pytest.fixture
async def in_memory_db():
    conn = await aiosqlite.connect(":memory:")
    await _configure_connection(conn)
    await init_db(connection=conn)
    yield conn
    await conn.close()


async def test_all_tables_created(in_memory_db: aiosqlite.Connection):
    cursor = await in_memory_db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [row[0] for row in await cursor.fetchall()]
    for expected in EXPECTED_TABLES:
        assert expected in tables, f"Missing table: {expected}"


async def test_ranking_config_seeded(in_memory_db: aiosqlite.Connection):
    cursor = await in_memory_db.execute("SELECT * FROM ranking_config WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row is not None
    assert row["mood_match_weight"] == 0.30
    assert row["recency_weight"] == 0.25
    assert row["half_life_days"] == 14.0


async def test_streaks_seeded(in_memory_db: aiosqlite.Connection):
    cursor = await in_memory_db.execute("SELECT * FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row is not None
    assert row["current_streak"] == 0
    assert row["total_books_finished"] == 0


async def test_foreign_keys_enabled(in_memory_db: aiosqlite.Connection):
    cursor = await in_memory_db.execute("PRAGMA foreign_keys")
    row = await cursor.fetchone()
    assert row[0] == 1


async def test_indexes_created(in_memory_db: aiosqlite.Connection):
    cursor = await in_memory_db.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
    )
    indexes = [row[0] for row in await cursor.fetchall()]
    expected_indexes = [
        "idx_book_tags_tag",
        "idx_book_tags_book_id",
        "idx_mood_logs_created",
        "idx_interactions_book",
    ]
    for expected in expected_indexes:
        assert expected in indexes, f"Missing index: {expected}"
