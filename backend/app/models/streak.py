"""Pydantic models for streak tracking and gamification."""

from pydantic import BaseModel, Field


class MilestoneResponse(BaseModel):
    milestone_type: str
    label: str
    description: str
    achieved_at: str


class NextMilestone(BaseModel):
    milestone_type: str
    label: str
    progress: int
    target: int


class ReadingPace(BaseModel):
    books_per_month: float
    avg_days_per_book: float | None = None
    current_book_days: int | None = None


class LeaderboardRecord(BaseModel):
    category: str
    value: float
    achieved_date: str | None = None
    book_title: str | None = None


class PersonalLeaderboard(BaseModel):
    records: list[LeaderboardRecord] = Field(default_factory=list)


class StreakUpdate(BaseModel):
    current_streak: int
    longest_streak: int
    streak_changed: bool
    reset: bool
    new_milestones: list[MilestoneResponse] = Field(default_factory=list)


class StreakStatus(BaseModel):
    current_streak: int
    longest_streak: int
    last_active_date: str | None = None
    total_books_finished: int
    total_check_ins: int
    reading_pace: ReadingPace
    milestones: list[MilestoneResponse] = Field(default_factory=list)
    next_milestone: NextMilestone | None = None
