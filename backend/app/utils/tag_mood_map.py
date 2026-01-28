"""Static mapping of book tags to ideal reader mood states, plus mood matching."""

import math

from app.models.mood import MoodVector

# Each entry: (energy, valence, cognitive_load)
# energy: -1.0 (very low) to 1.0 (very high)
# valence: -1.0 (negative) to 1.0 (positive)
# cognitive_load: 0.0 (light) to 1.0 (heavy)
TAG_MOOD_MAP: dict[str, tuple[float, float, float]] = {
    # Fiction genres
    "thriller": (0.7, 0.0, 0.6),
    "mystery": (0.5, 0.1, 0.6),
    "romance": (0.3, 0.7, 0.2),
    "horror": (0.6, -0.3, 0.5),
    "fantasy": (0.5, 0.4, 0.5),
    "science fiction": (0.5, 0.3, 0.7),
    "literary fiction": (0.3, 0.1, 0.7),
    "humor": (0.5, 0.8, 0.1),
    "satire": (0.4, 0.3, 0.5),
    "dystopian": (0.4, -0.3, 0.6),
    "adventure": (0.8, 0.5, 0.3),
    "historical fiction": (0.3, 0.2, 0.5),
    # Nonfiction genres
    "science": (0.4, 0.2, 0.8),
    "philosophy": (0.2, 0.0, 0.9),
    "psychology": (0.3, 0.1, 0.7),
    "self-improvement": (0.5, 0.5, 0.4),
    "biography": (0.3, 0.3, 0.4),
    "history": (0.3, 0.1, 0.6),
    "memoir": (0.3, 0.4, 0.3),
    "essays": (0.3, 0.2, 0.6),
    "travel": (0.6, 0.6, 0.2),
    "nature": (0.2, 0.5, 0.2),
    "true crime": (0.5, -0.2, 0.5),
    "business": (0.5, 0.2, 0.6),
    "economics": (0.3, 0.0, 0.7),
    # Mood/style descriptors
    "meditation": (-0.3, 0.3, 0.1),
    "mindfulness": (-0.2, 0.4, 0.1),
    "classic": (0.2, 0.1, 0.6),
    "short": (0.2, 0.3, 0.2),
    "nonfiction": (0.3, 0.2, 0.5),
    "fiction": (0.4, 0.3, 0.3),
    "cognitive science": (0.4, 0.2, 0.8),
    "neuroscience": (0.4, 0.1, 0.8),
    "stoicism": (0.1, 0.2, 0.5),
    "existentialism": (0.2, -0.1, 0.8),
    "political": (0.4, -0.1, 0.7),
}


def get_book_mood_centroid(tags: list[str]) -> list[float] | None:
    """Average the mood vectors of all matched tags.

    Returns [energy, valence, cognitive_load] or None if no tags match.
    """
    vectors = []
    for tag in tags:
        normalized = tag.strip().lower()
        if normalized in TAG_MOOD_MAP:
            vectors.append(TAG_MOOD_MAP[normalized])
    if not vectors:
        return None
    n = len(vectors)
    return [
        sum(v[0] for v in vectors) / n,
        sum(v[1] for v in vectors) / n,
        sum(v[2] for v in vectors) / n,
    ]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two vectors, shifted from [-1, 1] to [0, 1]."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.5
    raw = dot / (mag_a * mag_b)
    return (raw + 1) / 2


def compute_mood_match(book_tags: list[str], mood: MoodVector) -> float:
    """Cosine similarity between book's tag centroid and user's mood vector."""
    centroid = get_book_mood_centroid(book_tags)
    if centroid is None:
        return 0.5  # Neutral for books with no mapped tags
    mood_vec = [mood.energy, mood.valence, mood.cognitive_load]
    return _cosine_similarity(centroid, mood_vec)
