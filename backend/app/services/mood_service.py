"""Mood interpretation service — Claude LLM with static emoji fallback."""

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import anthropic

from app.config import settings
from app.database import get_db
from app.models.mood import MoodLogResponse, MoodVector
from app.utils.llm_retry import call_with_retry
from app.utils.mood_defaults import get_fallback_mood

logger = logging.getLogger(__name__)

# Lazy module-level AsyncAnthropic client. Built on first use, reused thereafter
# so the underlying httpx.AsyncClient connection pool isn't recreated per request.
_client: anthropic.AsyncAnthropic | None = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


MOOD_SYSTEM_PROMPT = """\
You are a mood analysis engine for a book recommendation system. \
Given a user's emoji selection and optional text, produce a mood vector \
and reading preference tags.

Respond with ONLY valid JSON, no markdown, no preamble:
{
    "energy": <float -1.0 to 1.0>,
    "valence": <float -1.0 to 1.0>,
    "cognitive_load": <float 0.0 to 1.0>,
    "preferred_tags": [<5-8 lowercase book subject tags that match this mood>],
    "summary": "<one sentence describing the reading state>"
}

Energy: -1 = exhausted/drained, 0 = neutral, 1 = highly energetic
Valence: -1 = very negative/sad, 0 = neutral, 1 = very positive/happy
Cognitive load: 0 = wants zero mental effort, 1 = craving intellectual challenge"""


async def interpret_mood(
    emoji: str,
    text: str | None = None,
) -> tuple[MoodVector, str | None, bool]:
    """Interpret mood via Claude, falling back to static map on failure.

    Returns (mood_vector, raw_llm_response, used_fallback).
    """
    if not settings.anthropic_api_key:
        logger.info("No Anthropic API key configured — using emoji fallback")
        return _build_fallback(emoji), None, True

    user_message = f"Emoji: {emoji}"
    if text:
        user_message += f" | Text: {text}"

    client = _get_client()
    try:
        response = await call_with_retry(
            lambda: client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=300,
                temperature=0.3,
                system=MOOD_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
        )
        content_block = response.content[0]
        raw_text = content_block.text  # type: ignore[union-attr]
        parsed = json.loads(raw_text)
        mood = MoodVector(**parsed)
        if not mood.summary:
            logger.warning(
                "Claude returned mood without 'summary' for emoji=%s — "
                "explanations will use fallback text",
                emoji,
            )
        return mood, raw_text, False

    except (anthropic.APIError, anthropic.APITimeoutError) as e:
        logger.warning("Claude API error during mood interpretation: %s", e)
        return _build_fallback(emoji), None, True
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        logger.warning("Failed to parse Claude mood response: %s", e)
        return _build_fallback(emoji), None, True


def _build_fallback(emoji: str) -> MoodVector:
    """Convert a static emoji map entry to a MoodVector."""
    data = get_fallback_mood(emoji)
    return MoodVector(**data)


async def save_mood_log(
    emoji: str,
    text_input: str | None,
    mood: MoodVector,
    raw_llm_response: str | None,
) -> MoodLogResponse:
    """Persist a mood check-in to the database."""
    db = await get_db()
    log_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()

    await db.execute(
        """INSERT INTO mood_logs (id, emoji, text_input, energy, valence,
           cognitive_load, preferred_tags, summary, raw_llm_response, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            log_id,
            emoji,
            text_input,
            mood.energy,
            mood.valence,
            mood.cognitive_load,
            json.dumps(mood.preferred_tags),
            mood.summary,
            raw_llm_response,
            now,
        ),
    )
    await db.commit()

    return MoodLogResponse(
        id=log_id,
        emoji=emoji,
        text_input=text_input,
        energy=mood.energy,
        valence=mood.valence,
        cognitive_load=mood.cognitive_load,
        preferred_tags=mood.preferred_tags,
        summary=mood.summary,
        created_at=now,
    )


async def get_latest_mood() -> MoodLogResponse | None:
    """Return the most recent mood log, or None if no check-ins exist."""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM mood_logs ORDER BY created_at DESC LIMIT 1")
    row = await cursor.fetchone()
    if not row:
        return None
    return _row_to_response(row)


async def get_mood_history(limit: int = 14) -> list[MoodLogResponse]:
    """Return the last N mood logs in reverse chronological order."""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM mood_logs ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = await cursor.fetchall()
    return [_row_to_response(row) for row in rows]


def _row_to_response(row: Any) -> MoodLogResponse:
    """Convert a database row to a MoodLogResponse."""
    r = dict(row)
    preferred_tags = json.loads(r["preferred_tags"]) if r.get("preferred_tags") else []
    return MoodLogResponse(
        id=r["id"],
        emoji=r["emoji"],
        text_input=r.get("text_input"),
        energy=r["energy"],
        valence=r["valence"],
        cognitive_load=r["cognitive_load"],
        preferred_tags=preferred_tags,
        summary=r.get("summary"),
        created_at=r["created_at"],
    )
