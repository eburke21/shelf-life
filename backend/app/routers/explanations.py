"""Explanation endpoints — refresh explanations for specific books."""

from fastapi import APIRouter, Depends

from app.auth import verify_token
from app.models.explanation import ExplanationRefreshRequest, ExplanationRefreshResponse
from app.services import explanation_service, mood_service
from app.services.book_service import get_book

router = APIRouter(
    prefix="/api/v1/explanations",
    dependencies=[Depends(verify_token)],
)


@router.post("/refresh", response_model=ExplanationRefreshResponse)
async def refresh_explanations(body: ExplanationRefreshRequest):
    """Regenerate explanations for specified books using the latest mood context."""
    latest_mood = await mood_service.get_latest_mood()
    if not latest_mood:
        return ExplanationRefreshResponse(explanations=[], failed=body.book_ids)

    # Build book data for the prompt
    books_data = []
    failed_ids = []
    for book_id in body.book_ids:
        book = await get_book(book_id)
        if not book:
            failed_ids.append(book_id)
            continue
        books_data.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "tags": book.tags,
                "rank": None,
                "final_score": None,
                "top_factor": None,
                "score_breakdown": None,
            }
        )

    if not books_data:
        return ExplanationRefreshResponse(explanations=[], failed=failed_ids)

    summary = latest_mood.summary or "mood check-in"
    explanations = await explanation_service.generate_explanations_batch(
        books=books_data,
        mood_summary=summary,
        mood_emoji=latest_mood.emoji,
    )

    if explanations:
        await explanation_service.cache_explanations(explanations, latest_mood.id)

    explanation_responses = [
        explanation_service.ExplanationResponse(
            book_id=e.book_id,
            explanation=e.explanation,
            signals_used=e.signals_used,
            created_at="",
        )
        for e in explanations
    ]

    # Track which book_ids didn't get explanations
    explained_ids = {e.book_id for e in explanations}
    for book_id in body.book_ids:
        if book_id not in explained_ids and book_id not in failed_ids:
            failed_ids.append(book_id)

    return ExplanationRefreshResponse(
        explanations=explanation_responses,
        failed=failed_ids,
    )
