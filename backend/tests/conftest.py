import aiosqlite
import pytest
from httpx import ASGITransport, AsyncClient

import app.database as database_module
from app.database import _configure_connection, init_db
from app.main import app


@pytest.fixture(autouse=True)
async def _setup_test_db():
    """Replace the global DB connection with an in-memory database for each test."""
    conn = await aiosqlite.connect(":memory:")
    await _configure_connection(conn)
    await init_db(connection=conn)

    # Patch the module-level connection so get_db() returns our test DB
    original = database_module._connection
    database_module._connection = conn

    yield

    database_module._connection = original
    await conn.close()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
