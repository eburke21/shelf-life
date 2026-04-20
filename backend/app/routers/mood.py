"""Mood check-in endpoints — submit mood, get latest, get history."""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Query

from app.auth import verify_token
from app.config import settings
from app.models.mood import (
    MilestoneInfo,
    MoodCheckInRequest,
    MoodCheckInResponse,
    MoodLogResponse,
    MoodVector,
)
from app.services import mood_service, streak_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/mood",
    dependencies=[Depends(verify_token)],
)


@router.post("", response_model=MoodCheckInResponse)
async def submit_mood(
    body: MoodCheckInRequest, background_tasks: BackgroundTasks
) -> MoodCheckInResponse:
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

    # Schedule explanation generation in the background — the LLM call is 3-10s
    # and shouldn't block the user-visible response. Frontend polls the ranked
    # shelf to pick up explanations as they become cached.
    if settings.anthropic_api_key:
        background_tasks.add_task(
            _generate_explanations_for_mood,
            log.id,
            log.emoji,
            mood_vector,
        )
        explanation_status = "pending"
    else:
        explanation_status = "none"

    # Update streak (cheap, in-process)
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
    mood_vector: MoodVector,
) -> str:
    """Generate and cache explanations for top 10 ranked books after mood check-in."""
    from app.models.ranking import RankedShelfResponse
    from app.services.book_service import get_ranked_shelf
    from app.services.explanation_service import (
        cache_explanations,
        generate_explanations_batch,
    )

    try:
        shelf = await get_ranked_shelf()
        # get_ranked_shelf returns `object` (deferred typing to dodge a circular
        # import); narrow it before accessing attributes.
        if not isinstance(shelf, RankedShelfResponse):
            return "none"
        books_data = []
        for book in shelf.books[:10]:
            breakdown = None
            if book.score_breakdown:
                breakdown = book.score_breakdown.model_dump()
            books_data.append(
                {
                    "id": book.id,
                    "title": book.title,
                    "author": book.author,
                    "tags": book.tags,
                    "rank": book.rank,
                    "final_score": book.final_score,
                    "top_factor": book.top_factor,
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
async def get_latest_mood() -> MoodLogResponse | None:
    return await mood_service.get_latest_mood()


@router.get("/history", response_model=list[MoodLogResponse])
async def get_mood_history(limit: int = Query(default=14, ge=1, le=100)) -> list[MoodLogResponse]:
    return await mood_service.get_mood_history(limit=limit)
