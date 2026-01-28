"""Unit tests for ranking scoring functions."""

from datetime import UTC, datetime, timedelta

import pytest

from app.utils.scoring import (
    compute_genre_saturation,
    compute_recency_score,
    compute_tag_similarity,
    normalize_priority,
)

# --- Recency decay ---


async def test_recency_at_zero_days():
    """Score at t=0 should be ~1.0."""
    now = datetime.now(UTC)
    assert compute_recency_score(now, half_life_days=14.0) == pytest.approx(1.0, abs=0.01)


async def test_recency_at_half_life():
    """Score at t=half_life should be ~0.5."""
    now = datetime.now(UTC)
    past = now - timedelta(days=14)
    score = compute_recency_score(past, half_life_days=14.0)
    assert score == pytest.approx(0.5, abs=0.02)


async def test_recency_at_four_half_lives():
    """Score at t=4*half_life should be ~0.0625."""
    now = datetime.now(UTC)
    past = now - timedelta(days=56)
    score = compute_recency_score(past, half_life_days=14.0)
    assert score == pytest.approx(0.0625, abs=0.01)


async def test_recency_very_old():
    """Score at 100 days should be near 0."""
    now = datetime.now(UTC)
    past = now - timedelta(days=100)
    score = compute_recency_score(past, half_life_days=14.0)
    assert score < 0.01


# --- Priority normalization ---


async def test_priority_normalization():
    assert normalize_priority(1) == 0.2
    assert normalize_priority(3) == 0.6
    assert normalize_priority(5) == 1.0


# --- Tag similarity (Jaccard) ---


async def test_tag_similarity_identical():
    assert compute_tag_similarity({"fiction", "thriller"}, {"fiction", "thriller"}) == 1.0


async def test_tag_similarity_disjoint():
    assert compute_tag_similarity({"fiction"}, {"science"}) == 0.0


async def test_tag_similarity_partial():
    score = compute_tag_similarity(
        {"fiction", "thriller", "mystery"}, {"fiction", "romance"}
    )
    # Intersection: {fiction} = 1, Union: 4 items
    assert score == pytest.approx(0.25)


async def test_tag_similarity_empty_sets():
    assert compute_tag_similarity(set(), set()) == 0.0
    assert compute_tag_similarity({"fiction"}, set()) == 0.0


# --- Genre saturation ---


async def test_genre_saturation_no_recent():
    assert compute_genre_saturation("fiction", []) == 0.0


async def test_genre_saturation_all_same():
    assert compute_genre_saturation("fiction", ["fiction"] * 5) == 1.0


async def test_genre_saturation_mixed():
    recent = ["fiction", "science", "fiction", "philosophy", "fiction"]
    assert compute_genre_saturation("fiction", recent) == pytest.approx(0.6)


async def test_genre_saturation_none_matching():
    recent = ["science", "philosophy", "history", "biography", "poetry"]
    assert compute_genre_saturation("fiction", recent) == 0.0
