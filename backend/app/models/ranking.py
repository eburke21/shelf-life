"""Pydantic models for ranking engine."""

from pydantic import BaseModel, Field


class ScoreBreakdown(BaseModel):
    """Raw unweighted signal values (0.0-1.0 each)."""

    mood_match: float
    recency_decay: float
    user_priority: float
    tag_similarity: float
    genre_saturation: float


class WeightedBreakdown(BaseModel):
    """Weighted contribution of each signal to final_score."""

    mood_match: float
    recency_decay: float
    user_priority: float
    tag_similarity: float
    diversity_penalty: float


class RankedBookResponse(BaseModel):
    id: str
    title: str
    author: str
    cover_url: str | None = None
    description: str | None = None
    page_count: int | None = None
    open_library_key: str | None = None
    google_books_id: str | None = None
    user_priority: int
    status: str
    added_at: str
    last_interacted_at: str
    finished_at: str | None = None
    tags: list[str] = Field(default_factory=list)
    rank: int | None = None
    final_score: float | None = None
    score_breakdown: ScoreBreakdown | None = None
    weighted_breakdown: WeightedBreakdown | None = None
    top_factor: str | None = None
    explanation: str | None = None


class MoodContext(BaseModel):
    last_mood: str
    mood_summary: str | None
    checked_in_at: str


class RankedShelfResponse(BaseModel):
    books: list[RankedBookResponse]
    total: int
    mood_context: MoodContext | None = None


class RankingConfig(BaseModel):
    mood_match_weight: float = 0.30
    recency_weight: float = 0.25
    user_priority_weight: float = 0.20
    tag_similarity_weight: float = 0.15
    diversity_penalty_weight: float = 0.10
    half_life_days: float = 14.0


class RankingConfigUpdate(BaseModel):
    mood_match_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    recency_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    user_priority_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    tag_similarity_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    diversity_penalty_weight: float | None = Field(default=None, ge=0.0, le=1.0)
    half_life_days: float | None = Field(default=None, ge=7.0, le=60.0)
