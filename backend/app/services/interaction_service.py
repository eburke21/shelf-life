import uuid
from datetime import UTC, datetime

from app.database import get_db


async def log_interaction(book_id: str, interaction_type: str) -> None:
    """Log an interaction event for a book."""
    db = await get_db()
    await db.execute(
        "INSERT INTO interactions (id, book_id, interaction_type, created_at) VALUES (?, ?, ?, ?)",
        (str(uuid.uuid4()), book_id, interaction_type, datetime.now(UTC).isoformat()),
    )
    await db.commit()
