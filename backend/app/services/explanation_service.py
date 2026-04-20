"""Explanation generation service — Claude LLM batch generation + SQLite caching."""

import json
import logging
import uuid
from datetime import UTC, datetime

import anthropic

from app.config import settings
from app.database import get_db
from app.models.explanation import BookExplanation, ExplanationResponse
from app.utils.llm_retry import call_with_retry

logger = logging.getLogger(__name__)

# Lazy module-level AsyncAnthropic client (see mood_service for rationale).
_client: anthropic.AsyncAnthropic | None = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


EXPLANATION_SYSTEM_PROMPT = """\
You are a literary recommendation engine. Given a user's current mood and a list \
of books with their ranking signals, generate a brief, personalized "why read this now" \
explanation for each book.

Each explanation must:
- Be 1-2 sentences, under 250 characters
- Reference the user's mood AND at least one book attribute (genre, theme, length, etc.)
- Feel specific to that book, not generic
- Use second person ("you")

Respond with ONLY valid JSON, no markdown, no preamble:
[
    {
        "book_id": "<id>",
        "explanation": "<why read this now>",
        "signals_used": ["<signal1>", "<signal2>"]
    }
]

Valid signals: "mood_match", "recency", "priority", "tag_similarity", "diversity"."""


async def generate_explanations_batch(
    books: list[dict],
    mood_summary: str,
    mood_emoji: str,
) -> list[BookExplanation]:
    """Generate explanations for a batch of ranked books via Claude.

    Args:
        books: List of dicts with keys: id, title, author, tags, rank, final_score,
               top_factor, score_breakdown.
        mood_summary: Text describing the user's current mood.
        mood_emoji: The emoji the user selected.

    Returns:
        List of BookExplanation, empty list on failure.
    """
    if not settings.anthropic_api_key:
        logger.info("No Anthropic API key — skipping explanation generation")
        return []

    book_descriptions = []
    for b in books:
        breakdown = b.get("score_breakdown", {})
        desc = (
            f'- [{b["id"]}] "{b["title"]}" by {b["author"]} '
            f"(rank #{b.get('rank', '?')}, tags: {', '.join(b.get('tags', [])[:5])})"
        )
        if breakdown:
            desc += (
                f" | mood_match={breakdown.get('mood_match', 0):.2f}"
                f", recency={breakdown.get('recency_decay', 0):.2f}"
                f", priority={breakdown.get('user_priority', 0):.2f}"
            )
        book_descriptions.append(desc)

    user_message = f"User mood: {mood_emoji} — {mood_summary}\n\nBooks to explain:\n" + "\n".join(
        book_descriptions
    )

    client = _get_client()
    try:
        response = await call_with_retry(
            lambda: client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                temperature=0.7,
                system=EXPLANATION_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
        )
        raw_text = response.content[0].text  # type: ignore[union-attr]
        parsed = json.loads(raw_text)

        if not isinstance(parsed, list):
            logger.warning("Claude returned non-list response for explanations")
            return []

        results = []
        valid_book_ids = {b["id"] for b in books}
        for item in parsed:
            book_id = item.get("book_id")
            explanation = item.get("explanation", "")
            if not book_id or book_id not in valid_book_ids:
                continue
            # Truncate at sentence boundary if over 280 chars
            if len(explanation) > 280:
                explanation = _truncate_at_sentence(explanation, 280)
            results.append(
                BookExplanation(
                    book_id=book_id,
                    explanation=explanation,
                    signals_used=item.get("signals_used", []),
                )
            )
        return results

    except (anthropic.APIError, anthropic.APITimeoutError) as e:
        logger.warning("Claude API error during explanation generation: %s", e)
        return []
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        logger.warning("Failed to parse Claude explanation response: %s", e)
        return []


def _truncate_at_sentence(text: str, max_len: int) -> str:
    """Truncate text at the last sentence boundary before max_len."""
    truncated = text[:max_len]
    # Find last sentence-ending punctuation
    for punct in [".", "!", "?"]:
        last_idx = truncated.rfind(punct)
        if last_idx > 0:
            return truncated[: last_idx + 1]
    # No sentence boundary found — hard truncate with ellipsis
    return truncated[: max_len - 3] + "..."


# --- Caching ---


async def cache_explanations(
    explanations: list[BookExplanation],
    mood_log_id: str,
) -> None:
    """Upsert explanations into the cache table."""
    db = await get_db()
    now = datetime.now(UTC).isoformat()
    for exp in explanations:
        await db.execute(
            """INSERT INTO explanations
               (id, book_id, mood_log_id, explanation, signals_used, created_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT (book_id, mood_log_id) DO UPDATE SET
                   explanation = excluded.explanation,
                   signals_used = excluded.signals_used,
                   created_at = excluded.created_at""",
            (
                str(uuid.uuid4()),
                exp.book_id,
                mood_log_id,
                exp.explanation,
                json.dumps(exp.signals_used),
                now,
            ),
        )
    await db.commit()


async def get_cached_explanations(
    book_ids: list[str],
    mood_log_id: str,
) -> dict[str, ExplanationResponse]:
    """Get cached explanations for a list of books, keyed by book_id."""
    if not book_ids:
        return {}
    db = await get_db()
    placeholders = ",".join("?" for _ in book_ids)
    cursor = await db.execute(
        f"""SELECT book_id, explanation, signals_used, created_at
            FROM explanations
            WHERE mood_log_id = ? AND book_id IN ({placeholders})""",
        [mood_log_id, *book_ids],
    )
    rows = await cursor.fetchall()
    result = {}
    for row in rows:
        signals = json.loads(row["signals_used"]) if row["signals_used"] else []
        result[row["book_id"]] = ExplanationResponse(
            book_id=row["book_id"],
            explanation=row["explanation"],
            signals_used=signals,
            created_at=row["created_at"],
        )
    return result


async def get_cached_explanation(
    book_id: str,
    mood_log_id: str,
) -> ExplanationResponse | None:
    """Get a single cached explanation."""
    results = await get_cached_explanations([book_id], mood_log_id)
    return results.get(book_id)
