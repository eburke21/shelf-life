"""Streak endpoints — get streak status and personal leaderboard."""

from fastapi import APIRouter, Depends

from app.auth import verify_token
from app.models.streak import PersonalLeaderboard, StreakStatus
from app.services import streak_service

router = APIRouter(
    prefix="/api/v1/streaks",
    dependencies=[Depends(verify_token)],
)


@router.get("", response_model=StreakStatus)
async def get_streak_status() -> StreakStatus:
    """Get full streak status including milestones, pace, and next milestone."""
    return await streak_service.get_streak_status()


@router.get("/leaderboard", response_model=PersonalLeaderboard)
async def get_leaderboard() -> PersonalLeaderboard:
    """Get personal best records."""
    return await streak_service.get_leaderboard()
