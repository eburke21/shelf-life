"""Pydantic models for mood check-in requests and responses."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MoodCheckInRequest(BaseModel):
    emoji: str
    text: str | None = None


class MoodVector(BaseModel):
    energy: float = Field(ge=-1.0, le=1.0)
    valence: float = Field(ge=-1.0, le=1.0)
    cognitive_load: float = Field(ge=0.0, le=1.0)
    preferred_tags: list[str] = Field(default_factory=list)
    summary: str | None = None


class MoodLogResponse(BaseModel):
    id: str
    emoji: str
    text_input: str | None = None
    energy: float
    valence: float
    cognitive_load: float
    preferred_tags: list[str] = Field(default_factory=list)
    summary: str | None = None
    created_at: str


class MilestoneInfo(BaseModel):
    milestone_type: str
    label: str
    description: str


class MoodCheckInResponse(BaseModel):
    mood_log_id: str
    mood_vector: MoodVector
    used_fallback: bool = False
    explanation_status: str = "none"
    new_milestones: list[MilestoneInfo] = Field(default_factory=list)
