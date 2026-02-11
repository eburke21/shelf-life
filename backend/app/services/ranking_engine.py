"""Core ranking engine — aggregates scoring signals and produces ranked results."""

from dataclasses import dataclass
from datetime import UTC, datetime

from app.models.mood import MoodVector
from app.models.ranking import RankingConfig, ScoreBreakdown, WeightedBreakdown
from app.utils.scoring import (
    compute_genre_saturation,
    compute_recency_score,
    compute_tag_similarity,
    normalize_priority,
)
from app.utils.tag_mood_map import compute_mood_match


@dataclass
class BookForRanking:
    id: str
    title: str
    author: str
    cover_url: str | None
    description: str | None
    page_count: int | None
    open_library_key: str | None
    google_books_id: str | None
    user_priority: int
    status: str
    added_at: str
    last_interacted_at: str
    finished_at: str | None
    tags: list[str]


@dataclass
class RankedBook:
    id: str
    title: str
    author: str
    cover_url: str | None
    description: str | None
    page_count: int | None
    open_library_key: str | None
    google_books_id: str | None
    user_priority: int
    status: str
    added_at: str
    last_interacted_at: str
    finished_at: str | None
    tags: list[str]
    rank: int
    final_score: float
    score_breakdown: ScoreBreakdown
    weighted_breakdown: WeightedBreakdown
    top_factor: str


FACTOR_LABELS = {
    "mood_match": "Mood Match",
    "recency_decay": "Recency",
    "user_priority": "Priority",
    "tag_similarity": "Tag Match",
}


def _get_primary_genre(tags: list[str]) -> str:
    """First tag is the primary genre."""
    return tags[0].lower() if tags else ""


def _top_contributing_factor(breakdown: WeightedBreakdown) -> str:
    """Return the label of the highest weighted contributing factor."""
    factors = {
        "mood_match": breakdown.mood_match,
        "recency_decay": breakdown.recency_decay,
        "user_priority": breakdown.user_priority,
        "tag_similarity": breakdown.tag_similarity,
    }
    top_key = max(factors, key=lambda k: factors[k])
    return FACTOR_LABELS[top_key]


def rank_shelf(
    books: list[BookForRanking],
    mood: MoodVector,
    config: RankingConfig,
    recent_genres: list[str],
) -> list[RankedBook]:
    """Rank books by aggregating 5 signals with configurable weights."""
    if not books:
        return []

    mood_tags = {t.lower() for t in mood.preferred_tags}
    scored: list[tuple[float, RankedBook]] = []

    for book in books:
        book_tags_lower = [t.lower() for t in book.tags]

        # Compute raw signals
        raw_mood = compute_mood_match(book_tags_lower, mood)
        last_dt = datetime.fromisoformat(book.last_interacted_at)
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=UTC)
        raw_recency = compute_recency_score(last_dt, config.half_life_days)
        raw_priority = normalize_priority(book.user_priority)
        raw_tag_sim = compute_tag_similarity(mood_tags, set(book_tags_lower))
        raw_saturation = compute_genre_saturation(
            _get_primary_genre(book_tags_lower), recent_genres
        )

        # Apply weights
        w_mood = config.mood_match_weight * raw_mood
        w_recency = config.recency_weight * raw_recency
        w_priority = config.user_priority_weight * raw_priority
        w_tag_sim = config.tag_similarity_weight * raw_tag_sim
        w_diversity = config.diversity_penalty_weight * raw_saturation

        final_score = w_mood + w_recency + w_priority + w_tag_sim - w_diversity

        raw_breakdown = ScoreBreakdown(
            mood_match=round(raw_mood, 4),
            recency_decay=round(raw_recency, 4),
            user_priority=round(raw_priority, 4),
            tag_similarity=round(raw_tag_sim, 4),
            genre_saturation=round(raw_saturation, 4),
        )

        weighted = WeightedBreakdown(
            mood_match=round(w_mood, 4),
            recency_decay=round(w_recency, 4),
            user_priority=round(w_priority, 4),
            tag_similarity=round(w_tag_sim, 4),
            diversity_penalty=round(-w_diversity, 4),
        )

        scored.append(
            (
                final_score,
                RankedBook(
                    id=book.id,
                    title=book.title,
                    author=book.author,
                    cover_url=book.cover_url,
                    description=book.description,
                    page_count=book.page_count,
                    open_library_key=book.open_library_key,
                    google_books_id=book.google_books_id,
                    user_priority=book.user_priority,
                    status=book.status,
                    added_at=book.added_at,
                    last_interacted_at=book.last_interacted_at,
                    finished_at=book.finished_at,
                    tags=book.tags,
                    rank=0,
                    final_score=round(final_score, 4),
                    score_breakdown=raw_breakdown,
                    weighted_breakdown=weighted,
                    top_factor=_top_contributing_factor(weighted),
                ),
            )
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    for i, (_, ranked_book) in enumerate(scored):
        ranked_book.rank = i + 1

    return [rb for _, rb in scored]
