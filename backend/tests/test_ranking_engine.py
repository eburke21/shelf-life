"""Tests for the ranking engine score aggregator."""

from datetime import UTC, datetime, timedelta

from app.models.mood import MoodVector
from app.models.ranking import RankingConfig
from app.services.ranking_engine import BookForRanking, rank_shelf


def _make_book(
    id: str = "b1",
    title: str = "Test",
    author: str = "Author",
    tags: list[str] | None = None,
    priority: int = 3,
    last_interacted: datetime | None = None,
    status: str = "want_to_read",
) -> BookForRanking:
    return BookForRanking(
        id=id,
        title=title,
        author=author,
        cover_url=None,
        description=None,
        page_count=None,
        open_library_key=None,
        google_books_id=None,
        user_priority=priority,
        status=status,
        added_at=datetime.now(UTC).isoformat(),
        last_interacted_at=(last_interacted or datetime.now(UTC)).isoformat(),
        finished_at=None,
        tags=tags or [],
    )


async def test_rank_different_moods_different_order():
    """Same books, different moods → different ordering."""
    books = [
        _make_book(id="calm", tags=["meditation", "mindfulness"]),
        _make_book(id="intense", tags=["thriller", "adventure"]),
    ]
    config = RankingConfig()

    calm_mood = MoodVector(energy=-0.3, valence=0.3, cognitive_load=0.1)
    calm_ranked = rank_shelf(books, calm_mood, config, [])
    assert calm_ranked[0].id == "calm"

    intense_mood = MoodVector(energy=0.8, valence=0.0, cognitive_load=0.6)
    intense_ranked = rank_shelf(books, intense_mood, config, [])
    assert intense_ranked[0].id == "intense"


async def test_recency_affects_ranking():
    """Recently interacted book ranks higher."""
    now = datetime.now(UTC)
    books = [
        _make_book(id="old", last_interacted=now - timedelta(days=60)),
        _make_book(id="new", last_interacted=now),
    ]
    config = RankingConfig()
    mood = MoodVector(energy=0.0, valence=0.0, cognitive_load=0.5)
    ranked = rank_shelf(books, mood, config, [])
    assert ranked[0].id == "new"


async def test_priority_affects_ranking():
    """High priority book beats low priority with similar signals."""
    books = [
        _make_book(id="low", priority=1),
        _make_book(id="high", priority=5),
    ]
    config = RankingConfig()
    mood = MoodVector(energy=0.0, valence=0.0, cognitive_load=0.5)
    ranked = rank_shelf(books, mood, config, [])
    assert ranked[0].id == "high"


async def test_genre_saturation_penalty():
    """After finishing many fiction books, fiction candidates penalized."""
    books = [
        _make_book(id="fiction", tags=["fiction"]),
        _make_book(id="science", tags=["science"]),
    ]
    config = RankingConfig()
    mood = MoodVector(energy=0.3, valence=0.2, cognitive_load=0.5)
    recent_genres = ["fiction", "fiction", "fiction", "fiction", "fiction"]
    ranked = rank_shelf(books, mood, config, recent_genres)
    assert ranked[0].id == "science"


async def test_score_breakdown_included():
    """Ranked books include both raw and weighted breakdowns."""
    books = [_make_book(tags=["thriller"])]
    config = RankingConfig()
    mood = MoodVector(energy=0.5, valence=0.0, cognitive_load=0.5)
    ranked = rank_shelf(books, mood, config, [])
    assert ranked[0].score_breakdown is not None
    assert ranked[0].weighted_breakdown is not None
    assert ranked[0].final_score is not None
    assert ranked[0].rank == 1
    assert ranked[0].top_factor is not None


async def test_raw_vs_weighted_values():
    """Raw values are unweighted; weighted values are raw * weight."""
    books = [_make_book(tags=["thriller"], priority=5)]
    config = RankingConfig()  # priority_weight = 0.20
    mood = MoodVector(energy=0.5, valence=0.0, cognitive_load=0.5)
    ranked = rank_shelf(books, mood, config, [])
    raw = ranked[0].score_breakdown
    weighted = ranked[0].weighted_breakdown
    # Raw priority = 5/5 = 1.0
    assert raw.user_priority == 1.0
    # Weighted priority = 1.0 * 0.20 = 0.20
    assert weighted.user_priority == 0.2


async def test_empty_shelf():
    """No books → empty list."""
    config = RankingConfig()
    mood = MoodVector(energy=0.5, valence=0.5, cognitive_load=0.5)
    assert rank_shelf([], mood, config, []) == []


async def test_single_book_gets_rank_1():
    """Single book gets rank 1."""
    books = [_make_book()]
    config = RankingConfig()
    mood = MoodVector(energy=0.0, valence=0.0, cognitive_load=0.5)
    ranked = rank_shelf(books, mood, config, [])
    assert len(ranked) == 1
    assert ranked[0].rank == 1
