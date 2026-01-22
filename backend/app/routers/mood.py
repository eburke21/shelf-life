"""Mood check-in endpoints — submit mood, get latest, get history."""

from fastapi import APIRouter, Depends, Query

from app.auth import verify_token
from app.models.mood import MoodCheckInRequest, MoodCheckInResponse, MoodLogResponse
from app.services import mood_service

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
    return MoodCheckInResponse(
        mood_log_id=log.id,
        mood_vector=mood_vector,
        used_fallback=used_fallback,
    )


@router.get("/latest", response_model=MoodLogResponse | None)
async def get_latest_mood():
    return await mood_service.get_latest_mood()


@router.get("/history", response_model=list[MoodLogResponse])
async def get_mood_history(limit: int = Query(default=14, ge=1, le=100)):
    return await mood_service.get_mood_history(limit=limit)
