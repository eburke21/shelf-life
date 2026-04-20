"""Tests for streak tracking, milestones, pace, leaderboard, and integration."""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import get_db
from app.main import app
from app.services.streak_service import (
    calculate_pace,
    get_leaderboard,
    get_streak_status,
    record_activity,
)
from app.utils.milestones import MILESTONE_DEFINITIONS, check_milestones

AUTH = {"Authorization": "Bearer dev-token"}


def _today() -> date:
    """UTC-based 'today' — mirrors streak_service to avoid tz drift in tests."""
    return datetime.now(UTC).date()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ─── Milestone Detection (Pure Function) ────────────────────────────


def test_milestone_definitions_have_required_keys():
    for mtype, defn in MILESTONE_DEFINITIONS.items():
        assert "target" in defn, f"{mtype} missing target"
        assert "label" in defn, f"{mtype} missing label"
        assert "description" in defn, f"{mtype} missing description"


def test_check_milestones_streak_3():
    result = check_milestones(current_streak=3, total_books=0, genre_count=0, achieved=set())
    assert "streak_3" in result


def test_check_milestones_streak_7_includes_3():
    result = check_milestones(current_streak=7, total_books=0, genre_count=0, achieved=set())
    assert "streak_3" in result
    assert "streak_7" in result


def test_check_milestones_skips_already_achieved():
    result = check_milestones(current_streak=7, total_books=0, genre_count=0, achieved={"streak_3"})
    assert "streak_3" not in result
    assert "streak_7" in result


def test_check_milestones_books():
    result = check_milestones(current_streak=0, total_books=5, genre_count=0, achieved=set())
    assert "books_5" in result


def test_check_milestones_genre_explorer():
    result = check_milestones(current_streak=0, total_books=0, genre_count=5, achieved=set())
    assert "genre_explorer" in result


def test_check_milestones_nothing_new():
    result = check_milestones(current_streak=2, total_books=4, genre_count=2, achieved=set())
    assert result == []


# ─── Streak Service ─────────────────────────────────────────────────


async def test_first_activity_starts_streak():
    update = await record_activity("check_in")
    assert update.current_streak == 1
    assert update.streak_changed is True
    assert update.reset is False


async def test_same_day_no_double_count():
    await record_activity("check_in")
    update = await record_activity("check_in")
    assert update.current_streak == 1
    assert update.streak_changed is False


async def test_consecutive_days_increment_streak():
    await record_activity("check_in")
    # Simulate yesterday by backdating last_active_date
    db = await get_db()
    yesterday = (_today() - timedelta(days=1)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ? WHERE id = 'default'",
        (yesterday,),
    )
    await db.commit()

    update = await record_activity("check_in")
    assert update.current_streak == 2
    assert update.streak_changed is True
    assert update.reset is False


async def test_48h_grace_period():
    """Two-day gap should still increment (grace period)."""
    await record_activity("check_in")
    db = await get_db()
    two_days_ago = (_today() - timedelta(days=2)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ? WHERE id = 'default'",
        (two_days_ago,),
    )
    await db.commit()

    update = await record_activity("check_in")
    assert update.current_streak == 2
    assert update.reset is False


async def test_72h_gap_resets_streak():
    """Three-day gap should reset the streak."""
    await record_activity("check_in")
    db = await get_db()
    three_days_ago = (_today() - timedelta(days=3)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 5 WHERE id = 'default'",
        (three_days_ago,),
    )
    await db.commit()

    update = await record_activity("check_in")
    assert update.current_streak == 1
    assert update.reset is True


async def test_streak_updates_longest():
    await record_activity("check_in")
    db = await get_db()
    yesterday = (_today() - timedelta(days=1)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 9 WHERE id = 'default'",
        (yesterday,),
    )
    await db.commit()

    update = await record_activity("check_in")
    assert update.current_streak == 10
    assert update.longest_streak == 10


async def test_check_in_increments_total():
    await record_activity("check_in")
    await record_activity("check_in")
    db = await get_db()
    cursor = await db.execute("SELECT total_check_ins FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row["total_check_ins"] == 2


async def test_book_complete_increments_total():
    await record_activity("book_complete")
    db = await get_db()
    cursor = await db.execute("SELECT total_books_finished FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row["total_books_finished"] == 1


async def test_milestone_triggers_on_streak_3():
    """Streak reaching 3 should trigger the Getting Started milestone."""
    db = await get_db()
    yesterday = (_today() - timedelta(days=1)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 2 WHERE id = 'default'",
        (yesterday,),
    )
    await db.commit()

    update = await record_activity("check_in")
    assert update.current_streak == 3
    assert len(update.new_milestones) >= 1
    types = [m.milestone_type for m in update.new_milestones]
    assert "streak_3" in types


async def test_milestone_does_not_retrigger():
    """Already-achieved milestones should not appear again."""
    db = await get_db()
    # Pre-insert milestone
    await db.execute(
        """INSERT INTO milestones (id, milestone_type, achieved_at)
        VALUES ('m1', 'streak_3', '2026-01-01')"""
    )
    yesterday = (_today() - timedelta(days=1)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 2 WHERE id = 'default'",
        (yesterday,),
    )
    await db.commit()

    update = await record_activity("check_in")
    types = [m.milestone_type for m in update.new_milestones]
    assert "streak_3" not in types


# ─── Streak Status ──────────────────────────────────────────────────


async def test_streak_status_initial():
    status = await get_streak_status()
    assert status.current_streak == 0
    assert status.longest_streak == 0
    assert status.total_books_finished == 0
    assert status.total_check_ins == 0


async def test_streak_status_after_activity():
    await record_activity("check_in")
    status = await get_streak_status()
    assert status.current_streak == 1
    assert status.total_check_ins == 1


async def test_streak_status_expired():
    """Streak should show 0 if last_active_date is > 2 days ago."""
    await record_activity("check_in")
    db = await get_db()
    old_date = (_today() - timedelta(days=5)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 10 WHERE id = 'default'",
        (old_date,),
    )
    await db.commit()

    status = await get_streak_status()
    assert status.current_streak == 0  # Expired


async def test_streak_status_has_next_milestone():
    await record_activity("check_in")
    status = await get_streak_status()
    assert status.next_milestone is not None
    assert status.next_milestone.milestone_type == "streak_3"
    assert status.next_milestone.progress == 1
    assert status.next_milestone.target == 3


# ─── Pace Calculator ────────────────────────────────────────────────


async def test_pace_no_finished_books():
    pace = await calculate_pace()
    assert pace.books_per_month == 0.0
    assert pace.avg_days_per_book is None
    assert pace.current_book_days is None


# ─── Leaderboard ────────────────────────────────────────────────────


async def test_leaderboard_initial():
    lb = await get_leaderboard()
    assert isinstance(lb.records, list)


async def test_leaderboard_longest_streak():
    await record_activity("check_in")
    lb = await get_leaderboard()
    streak_records = [r for r in lb.records if r.category == "Longest Streak"]
    assert len(streak_records) == 1
    assert streak_records[0].value == 1.0


# ─── API Endpoints ──────────────────────────────────────────────────


async def test_get_streaks_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/streaks", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert "current_streak" in data
    assert "milestones" in data
    assert "reading_pace" in data


async def test_get_leaderboard_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/streaks/leaderboard", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert "records" in data


async def test_streaks_requires_auth(client: AsyncClient):
    resp = await client.get("/api/v1/streaks")
    assert resp.status_code == 401


# ─── Integration: Mood Check-in → Streak ────────────────────────────


async def test_mood_checkin_increments_streak(client: AsyncClient):
    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "😊"},
            headers=AUTH,
        )
    assert resp.status_code == 200

    streak_resp = await client.get("/api/v1/streaks", headers=AUTH)
    data = streak_resp.json()
    assert data["current_streak"] == 1
    assert data["total_check_ins"] == 1


async def test_mood_checkin_returns_milestones(client: AsyncClient):
    """Streak reaching 3 via mood check-in should return milestones."""
    db = await get_db()
    yesterday = (_today() - timedelta(days=1)).isoformat()
    await db.execute(
        "UPDATE streaks SET last_active_date = ?, current_streak = 2 WHERE id = 'default'",
        (yesterday,),
    )
    await db.commit()

    with patch("app.services.mood_service.settings") as mock_settings:
        mock_settings.anthropic_api_key = ""
        resp = await client.post(
            "/api/v1/mood",
            json={"emoji": "🔥"},
            headers=AUTH,
        )
    data = resp.json()
    assert "new_milestones" in data
    types = [m["milestone_type"] for m in data["new_milestones"]]
    assert "streak_3" in types


# ─── Integration: Book Finish → Streak ──────────────────────────────


async def test_book_finish_increments_streak(client: AsyncClient):
    # Create a book
    resp = await client.post(
        "/api/v1/books",
        json={"title": "Test Book", "author": "Author"},
        headers=AUTH,
    )
    book_id = resp.json()["id"]

    # Finish it
    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )
    assert resp.status_code == 200

    streak_resp = await client.get("/api/v1/streaks", headers=AUTH)
    data = streak_resp.json()
    assert data["total_books_finished"] == 1


async def test_book_finish_returns_milestones(client: AsyncClient):
    """Finishing 5th book should trigger books_5 milestone."""
    db = await get_db()
    await db.execute(
        "UPDATE streaks SET total_books_finished = 4, last_active_date = ? WHERE id = 'default'",
        (_today().isoformat(),),
    )
    await db.commit()

    resp = await client.post(
        "/api/v1/books",
        json={"title": "Book Five", "author": "Author"},
        headers=AUTH,
    )
    book_id = resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )
    data = resp.json()
    assert "new_milestones" in data
    types = [m["milestone_type"] for m in data["new_milestones"]]
    assert "books_5" in types


async def test_book_refinish_no_double_count(client: AsyncClient):
    """Updating an already-finished book to finished again shouldn't double-count."""
    resp = await client.post(
        "/api/v1/books",
        json={"title": "Already Done", "author": "Author"},
        headers=AUTH,
    )
    book_id = resp.json()["id"]

    # Finish it
    await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )

    streak_resp = await client.get("/api/v1/streaks", headers=AUTH)
    count_before = streak_resp.json()["total_books_finished"]

    # "Re-finish" it
    await client.patch(
        f"/api/v1/books/{book_id}",
        json={"status": "finished"},
        headers=AUTH,
    )

    streak_resp = await client.get("/api/v1/streaks", headers=AUTH)
    count_after = streak_resp.json()["total_books_finished"]
    assert count_after == count_before  # No double count
