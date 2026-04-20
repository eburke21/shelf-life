"""Explanation endpoints — refresh explanations for specific books."""

import logging

from fastapi import APIRouter, Depends

from app.auth import verify_token
from app.models.explanation import (
    ExplanationRefreshRequest,
    ExplanationRefreshResponse,
    ExplanationResponse,
)
from app.models.mood import MoodLogResponse
from app.services import explanation_service, mood_service
from app.services.book_service import get_book

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/explanations",
    dependencies=[Depends(verify_token)],
)


@router.post("/refresh", response_model=ExplanationRefreshResponse)
async def refresh_explanations(
    body: ExplanationRefreshRequest,
) -> ExplanationRefreshResponse:
    """Regenerate explanations for specified books using the latest mood context.

    Strategy: try a single batch call first. If Claude silently drops some books
    from the response, retry just the missing ones one at a time. Only books
    that fail BOTH the batch and the per-book retry are reported as failed.
    """
    latest_mood = await mood_service.get_latest_mood()
    if not latest_mood:
        return ExplanationRefreshResponse(explanations=[], failed=body.book_ids)

    # Resolve book_ids -> book data, separating not-found from to-attempt
    books_data: list[dict] = []
    not_found: list[str] = []
    for book_id in body.book_ids:
        # log_view=False: refresh is a system action, not user navigation
        book = await get_book(book_id, log_view=False)
        if not book:
            not_found.append(book_id)
            continue
        books_data.append(_book_to_prompt_dict(book))

    if not books_data:
        return ExplanationRefreshResponse(explanations=[], failed=not_found)

    # First pass: batch
    explanations = await _generate_and_cache(books_data, latest_mood)

    # Second pass: per-book retry for any silently dropped from the batch.
    # This recovers from Claude trimming the JSON when output gets long.
    explained_ids = {e.book_id for e in explanations}
    missing_books = [b for b in books_data if b["id"] not in explained_ids]
    if missing_books:
        logger.info(
            "Batch dropped %d/%d books — retrying individually",
            len(missing_books),
            len(books_data),
        )
        for book_data in missing_books:
            single = await _generate_and_cache([book_data], latest_mood)
            explanations.extend(single)

    explained_ids = {e.book_id for e in explanations}
    failed_after_retry = [b["id"] for b in books_data if b["id"] not in explained_ids]

    return ExplanationRefreshResponse(
        explanations=[
            ExplanationResponse(
                book_id=e.book_id,
                explanation=e.explanation,
                signals_used=e.signals_used,
                created_at="",
            )
            for e in explanations
        ],
        failed=not_found + failed_after_retry,
    )


def _book_to_prompt_dict(book: object) -> dict:
    """Shape a BookResponse into the dict that explanation_service expects."""
    return {
        "id": book.id,  # type: ignore[attr-defined]
        "title": book.title,  # type: ignore[attr-defined]
        "author": book.author,  # type: ignore[attr-defined]
        "tags": book.tags,  # type: ignore[attr-defined]
        "rank": None,
        "final_score": None,
        "top_factor": None,
        "score_breakdown": None,
    }


async def _generate_and_cache(
    books_data: list[dict],
    latest_mood: MoodLogResponse,
) -> list:
    """Call Claude, cache results. Returns list (possibly empty) of BookExplanation."""
    summary = latest_mood.summary or "mood check-in"
    explanations = await explanation_service.generate_explanations_batch(
        books=books_data,
        mood_summary=summary,
        mood_emoji=latest_mood.emoji,
    )
    if explanations:
        await explanation_service.cache_explanations(explanations, latest_mood.id)
    return explanations
