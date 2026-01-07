import os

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


async def close_db() -> None:
    global _connection
    if _connection is not None:
        await _connection.close()
        _connection = None
