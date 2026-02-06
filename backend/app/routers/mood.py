"""Mood check-in endpoints — submit mood, get latest, get history."""

import logging

from fastapi import APIRouter, Depends, Query

from app.auth import verify_token
from app.models.mood import MilestoneInfo, MoodCheckInRequest, MoodCheckInResponse, MoodLogResponse
from app.services import mood_service, streak_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/mood",
    dependencies=[Depends(verify_token)],
)


@router.post("", response_model=MoodCheckInResponse)
async def submit_mood(body: MoodCheckInRequest):
    mood_vector, raw_response, used_fallback = await mood_service.interpret_mood(
        emoji=body.emoji,
        text=body.text,
    )
    log = await mood_service.save_mood_log(
        emoji=body.emoji,
        text_input=body.text,
        mood=mood_vector,
        raw_llm_response=raw_response,
    )

    # Generate explanations for top 10 ranked books
    explanation_status = await _generate_explanations_for_mood(log.id, log.emoji, mood_vector)

    # Update streak
    streak_update = await streak_service.record_activity("check_in")
    milestones = [
        MilestoneInfo(
            milestone_type=m.milestone_type,
            label=m.label,
            description=m.description,
        )
        for m in streak_update.new_milestones
    ]

    return MoodCheckInResponse(
        mood_log_id=log.id,
        mood_vector=mood_vector,
        used_fallback=used_fallback,
        explanation_status=explanation_status,
        new_milestones=milestones,
    )


async def _generate_explanations_for_mood(
    mood_log_id: str,
    mood_emoji: str,
    mood_vector: object,
) -> str:
    """Generate and cache explanations for top 10 ranked books after mood check-in."""
    from app.services.book_service import get_ranked_shelf
    from app.services.explanation_service import (
        cache_explanations,
        generate_explanations_batch,
    )

    try:
        shelf = await get_ranked_shelf()
        books_data = []
        for book in shelf.books[:10]:  # type: ignore[attr-defined]
            breakdown = None
            if book.score_breakdown:  # type: ignore[union-attr]
                breakdown = book.score_breakdown.model_dump()  # type: ignore[union-attr]
            books_data.append(
                {
                    "id": book.id,  # type: ignore[union-attr]
                    "title": book.title,  # type: ignore[union-attr]
                    "author": book.author,  # type: ignore[union-attr]
                    "tags": book.tags,  # type: ignore[union-attr]
                    "rank": book.rank,  # type: ignore[union-attr]
                    "final_score": book.final_score,  # type: ignore[union-attr]
                    "top_factor": book.top_factor,  # type: ignore[union-attr]
                    "score_breakdown": breakdown,
                }
            )

        if not books_data:
            return "none"

        summary = getattr(mood_vector, "summary", None) or "mood check-in"
        explanations = await generate_explanations_batch(
            books=books_data,
            mood_summary=summary,
            mood_emoji=mood_emoji,
        )

        if explanations:
            await cache_explanations(explanations, mood_log_id)
            return "ready"
        return "failed"

    except Exception:
        logger.exception("Failed to generate explanations after mood check-in")
        return "failed"


@router.get("/latest", response_model=MoodLogResponse | None)
async def get_latest_mood():
    return await mood_service.get_latest_mood()


@router.get("/history", response_model=list[MoodLogResponse])
async def get_mood_history(limit: int = Query(default=14, ge=1, le=100)):
    return await mood_service.get_mood_history(limit=limit)
