"""Pure scoring functions for the ranking engine."""

import math
from datetime import UTC, datetime

# Half-life decay constant: if score = e^(-k*t) is to halve at t = half_life,
# then k = ln(2) / half_life. Using the named constant keeps the formula
# self-documenting instead of leaving an unexplained 0.693 in the expression.
_LN_2 = math.log(2)
_SECONDS_PER_DAY = 86400


def compute_recency_score(
    last_interaction: datetime,
    half_life_days: float = 14.0,
) -> float:
    """Exponential decay: score halves every `half_life_days`."""
    now = datetime.now(UTC)
    days_elapsed = (now - last_interaction).total_seconds() / _SECONDS_PER_DAY
    return math.exp(-_LN_2 * days_elapsed / half_life_days)


def normalize_priority(priority: int) -> float:
    """Normalize 1-5 priority to 0.0-1.0."""
    return priority / 5.0


def compute_tag_similarity(
    mood_tags: set[str],
    book_tags: set[str],
) -> float:
    """Jaccard similarity between mood's preferred_tags and book's tags."""
    if not mood_tags or not book_tags:
        return 0.0
    intersection = mood_tags & book_tags
    union = mood_tags | book_tags
    return len(intersection) / len(union)


def compute_genre_saturation(
    book_genre: str,
    recent_genres: list[str],
    window: int = 5,
) -> float:
    """Proportion of recent reads sharing this book's primary genre."""
    if not recent_genres:
        return 0.0
    windowed = recent_genres[-window:]
    same_count = sum(1 for g in windowed if g == book_genre)
    return same_count / window
