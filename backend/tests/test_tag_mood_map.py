"""Unit tests for tag-to-mood mapping and mood matching."""

import pytest

from app.models.mood import MoodVector
from app.utils.tag_mood_map import compute_mood_match, get_book_mood_centroid


async def test_centroid_single_tag():
    """Single known tag returns that tag's vector."""
    centroid = get_book_mood_centroid(["thriller"])
    assert centroid is not None
    assert len(centroid) == 3
    assert centroid == pytest.approx([0.7, 0.0, 0.6], abs=0.01)


async def test_centroid_multiple_tags():
    """Multiple tags returns average of their vectors."""
    centroid = get_book_mood_centroid(["thriller", "romance"])
    assert centroid is not None
    # thriller (0.7, 0.0, 0.6) + romance (0.3, 0.7, 0.2) / 2
    assert centroid[0] == pytest.approx(0.5, abs=0.01)
    assert centroid[1] == pytest.approx(0.35, abs=0.01)
    assert centroid[2] == pytest.approx(0.4, abs=0.01)


async def test_centroid_no_matching_tags():
    """Unknown tags return None."""
    centroid = get_book_mood_centroid(["obscure_tag_xyz"])
    assert centroid is None


async def test_centroid_empty_tags():
    centroid = get_book_mood_centroid([])
    assert centroid is None


async def test_centroid_mixed_known_unknown():
    """Only known tags contribute to the centroid."""
    centroid = get_book_mood_centroid(["thriller", "unknown_tag"])
    assert centroid is not None
    assert centroid == pytest.approx([0.7, 0.0, 0.6], abs=0.01)


async def test_mood_match_high_similarity():
    """Low-energy calm user + meditation book → decent match."""
    mood = MoodVector(energy=-0.3, valence=-0.2, cognitive_load=0.2)
    score = compute_mood_match(["meditation", "mindfulness"], mood)
    assert score > 0.5


async def test_mood_match_low_similarity():
    """Calm low-energy user + thriller book → lower score."""
    mood = MoodVector(energy=-0.5, valence=0.5, cognitive_load=0.1)
    score = compute_mood_match(["thriller", "action"], mood)
    assert score < 0.6


async def test_mood_match_no_tags():
    """No matching tags → neutral 0.5."""
    mood = MoodVector(energy=0.5, valence=0.5, cognitive_load=0.5)
    score = compute_mood_match(["unknown_tag"], mood)
    assert score == 0.5


async def test_mood_match_empty_tags_neutral():
    """Empty tag list → neutral 0.5 (centroid returns None)."""
    mood = MoodVector(energy=0.5, valence=0.5, cognitive_load=0.5)
    assert compute_mood_match([], mood) == 0.5


@pytest.mark.parametrize(
    "mood",
    [
        MoodVector(energy=-1.0, valence=-1.0, cognitive_load=0.0),
        MoodVector(energy=0.0, valence=0.0, cognitive_load=0.5),
        MoodVector(energy=1.0, valence=1.0, cognitive_load=1.0),
    ],
    ids=["min", "neutral", "max"],
)
async def test_mood_match_unmapped_book_returns_neutral_regardless_of_mood(mood):
    """Books with only unmapped tags get a constant 0.5 — no mood can sway them.

    This documents the contract: an unmapped book is neither rewarded nor
    penalized for the user's mood, so it ranks predictably between matched and
    anti-matched books.
    """
    assert compute_mood_match(["totally_obscure_subject"], mood) == 0.5


async def test_mood_match_focused_user_science():
    """High cognitive load mood + science book → high match."""
    mood = MoodVector(energy=0.4, valence=0.2, cognitive_load=0.8)
    score = compute_mood_match(["science", "cognitive science"], mood)
    assert score > 0.9
