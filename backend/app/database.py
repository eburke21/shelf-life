import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aiosqlite

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shelflife.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schema.sql")

_connection: aiosqlite.Connection | None = None


def _get_db_path() -> str:
    db_path = DB_PATH
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return db_path


async def _configure_connection(conn: aiosqlite.Connection) -> None:
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA journal_mode=WAL")
    await conn.execute("PRAGMA foreign_keys=ON")


async def get_db() -> aiosqlite.Connection:
    global _connection
    if _connection is None:
        db_path = _get_db_path()
        _connection = await aiosqlite.connect(db_path)
        await _configure_connection(_connection)
    return _connection


async def init_db(connection: aiosqlite.Connection | None = None) -> None:
    """Initialize the database with schema on first run.

    Accepts an optional connection for testing (e.g., in-memory DB).
    """
    db = connection if connection is not None else await get_db()
    if os.path.exists(SCHEMA_PATH):
        with open(SCHEMA_PATH) as f:
            schema_sql = f.read()
        await db.executescript(schema_sql)
        await db.commit()
    await _apply_migrations(db)


async def _apply_migrations(db: aiosqlite.Connection) -> None:
    """Idempotent column-addition migrations for already-existing databases.

    `CREATE TABLE IF NOT EXISTS` in schema.sql only creates *new* tables,
    so columns added after a database is in use must be applied here.
    """
    await _add_column_if_missing(db, "mood_logs", "summary", "TEXT")
    await _add_column_if_missing(db, "book_tags", "position", "INTEGER NOT NULL DEFAULT 0")
    await db.commit()


async def _add_column_if_missing(
    db: aiosqlite.Connection,
    table: str,
    column: str,
    column_type: str,
) -> None:
    cursor = await db.execute(f"PRAGMA table_info({table})")
    existing = {row[1] for row in await cursor.fetchall()}
    if column not in existing:
        await db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")


async def close_db() -> None:
    global _connection
    if _connection is not None:
        await _connection.close()
        _connection = None


@asynccontextmanager
async def transaction() -> AsyncIterator[aiosqlite.Connection]:
    """Wrap a multi-statement write in BEGIN IMMEDIATE / COMMIT (or ROLLBACK).

    Use for service-layer operations that issue multiple writes that must
    succeed or fail as a unit (e.g. update_book + log_interaction,
    record_activity + insert_milestone).

    NOTE: ShelfLife uses a single shared SQLite connection (see get_db).
    This context manager provides transactional integrity for the wrapped
    block, but does not provide isolation between concurrent coroutines —
    that requires per-request connections, which is out of scope for this
    single-user MVP. See dev-docs/deploy.md for the full story.
    """
    db = await get_db()
    await db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except Exception:
        await db.rollback()
        raise
    else:
        await db.commit()
