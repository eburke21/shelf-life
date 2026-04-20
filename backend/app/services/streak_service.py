"""Streak tracking service — daily activity streaks, milestones, pace, leaderboard."""

import uuid
from datetime import UTC, datetime

from app.database import get_db
from app.models.streak import (
    LeaderboardRecord,
    MilestoneResponse,
    NextMilestone,
    PersonalLeaderboard,
    ReadingPace,
    StreakStatus,
    StreakUpdate,
)
from app.utils.milestones import MILESTONE_DEFINITIONS, check_milestones


async def record_activity(activity_type: str) -> StreakUpdate:
    """Record a daily activity (check_in or book_complete).

    Streak logic:
    - Same day as last_active_date → no change (already counted today)
    - Yesterday or day before (48h grace) → increment current_streak
    - Older → reset current_streak to 1

    Also updates total_check_ins or total_books_finished.
    """
    db = await get_db()
    cursor = await db.execute("SELECT * FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row is not None  # Seeded in schema.sql

    now_utc = datetime.now(UTC)
    today = now_utc.date()
    today_str = today.isoformat()
    now_iso = now_utc.isoformat()

    current_streak: int = row["current_streak"] or 0
    longest_streak: int = row["longest_streak"] or 0
    total_books: int = row["total_books_finished"] or 0
    total_checkins: int = row["total_check_ins"] or 0
    last_active: str | None = row["last_active_date"]

    streak_changed = False
    was_reset = False

    if last_active:
        last_active_date = datetime.fromisoformat(last_active).date()
        days_since = (today - last_active_date).days

        if days_since == 0:
            # Already active today — no streak change
            pass
        elif days_since <= 2:
            # Yesterday or day before (48h grace) → increment
            current_streak += 1
            streak_changed = True
        else:
            # Gap > 48h → reset
            current_streak = 1
            streak_changed = True
            was_reset = True
    else:
        # First ever activity
        current_streak = 1
        streak_changed = True

    if current_streak > longest_streak:
        longest_streak = current_streak

    # Update counters
    if activity_type == "check_in":
        total_checkins += 1
    elif activity_type == "book_complete":
        total_books += 1

    await db.execute(
        """UPDATE streaks SET
            current_streak = ?,
            longest_streak = ?,
            last_active_date = ?,
            total_books_finished = ?,
            total_check_ins = ?,
            updated_at = ?
        WHERE id = 'default'""",
        (current_streak, longest_streak, today_str, total_books, total_checkins, now_iso),
    )
    await db.commit()

    # Check for new milestones
    new_milestones = await _check_and_record_milestones(
        current_streak=current_streak,
        total_books=total_books,
    )

    return StreakUpdate(
        current_streak=current_streak,
        longest_streak=longest_streak,
        streak_changed=streak_changed,
        reset=was_reset,
        new_milestones=new_milestones,
    )


async def _check_and_record_milestones(
    current_streak: int,
    total_books: int,
) -> list[MilestoneResponse]:
    """Check for newly achieved milestones and record them."""
    db = await get_db()

    # Get already achieved milestones
    cursor = await db.execute("SELECT milestone_type FROM milestones")
    rows = await cursor.fetchall()
    achieved = {row["milestone_type"] for row in rows}

    # Check for genre_explorer milestone
    genre_count = await _count_unique_finished_genres()

    new_milestones = check_milestones(
        current_streak=current_streak,
        total_books=total_books,
        genre_count=genre_count,
        achieved=achieved,
    )

    now_iso = datetime.now(UTC).isoformat()
    recorded: list[MilestoneResponse] = []

    for milestone in new_milestones:
        defn = MILESTONE_DEFINITIONS[milestone]
        await db.execute(
            "INSERT INTO milestones (id, milestone_type, achieved_at) VALUES (?, ?, ?)",
            (str(uuid.uuid4()), milestone, now_iso),
        )
        recorded.append(
            MilestoneResponse(
                milestone_type=milestone,
                label=str(defn["label"]),
                description=str(defn["description"]),
                achieved_at=now_iso,
            )
        )

    if recorded:
        await db.commit()

    return recorded


async def _count_unique_finished_genres() -> int:
    """Count unique primary genres (position=0 tag) across finished books.

    Uses the same "primary genre = position 0" definition as ranking_engine
    and book_service.get_recent_finished_genres for consistency.
    """
    db = await get_db()
    cursor = await db.execute(
        """SELECT COUNT(DISTINCT bt.tag) AS n
        FROM books b
        JOIN book_tags bt ON bt.book_id = b.id AND bt.position = 0
        WHERE b.status = 'finished'"""
    )
    row = await cursor.fetchone()
    return row["n"] if row else 0


async def get_streak_status() -> StreakStatus:
    """Get full streak status including milestones and pace."""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    assert row is not None  # Seeded in schema.sql

    # Check if streak has expired (gap > 48h since last_active_date)
    current_streak: int = row["current_streak"] or 0
    if row["last_active_date"]:
        last_active = datetime.fromisoformat(row["last_active_date"]).date()
        days_since = (datetime.now(UTC).date() - last_active).days
        if days_since > 2:
            current_streak = 0

    # Get all achieved milestones
    cursor = await db.execute("SELECT * FROM milestones ORDER BY achieved_at DESC")
    milestone_rows = await cursor.fetchall()
    milestones = [
        MilestoneResponse(
            milestone_type=m["milestone_type"],
            label=str(
                MILESTONE_DEFINITIONS.get(m["milestone_type"], {}).get("label", m["milestone_type"])
            ),
            description=str(
                MILESTONE_DEFINITIONS.get(m["milestone_type"], {}).get("description", "")
            ),
            achieved_at=m["achieved_at"],
        )
        for m in milestone_rows
    ]

    # Determine next milestone
    achieved_types = {m.milestone_type for m in milestones}
    next_milestone = _find_next_milestone(
        current_streak=current_streak,
        total_books=row["total_books_finished"] or 0,
        achieved=achieved_types,
    )

    # Calculate reading pace
    pace = await calculate_pace()

    return StreakStatus(
        current_streak=current_streak,
        longest_streak=row["longest_streak"] or 0,
        last_active_date=row["last_active_date"],
        total_books_finished=row["total_books_finished"] or 0,
        total_check_ins=row["total_check_ins"] or 0,
        reading_pace=pace,
        milestones=milestones,
        next_milestone=next_milestone,
    )


def _find_next_milestone(
    current_streak: int,
    total_books: int,
    achieved: set[str],
) -> NextMilestone | None:
    """Find the closest unachieved milestone with progress."""
    candidates: list[tuple[str, int, int]] = []  # (type, progress, target)

    for mtype, defn in MILESTONE_DEFINITIONS.items():
        if mtype in achieved:
            continue
        target = int(defn["target"])
        if mtype.startswith("streak_"):
            progress = min(current_streak, target)
        elif mtype.startswith("books_"):
            progress = min(total_books, target)
        else:
            # genre_explorer etc — use 0 for now
            progress = 0
        candidates.append((mtype, progress, target))

    if not candidates:
        return None

    # Sort by closest to completion (highest progress/target ratio)
    candidates.sort(key=lambda c: c[1] / c[2] if c[2] > 0 else 0, reverse=True)
    best = candidates[0]
    defn = MILESTONE_DEFINITIONS[best[0]]

    return NextMilestone(
        milestone_type=best[0],
        label=str(defn["label"]),
        progress=best[1],
        target=best[2],
    )


async def calculate_pace() -> ReadingPace:
    """Calculate reading pace from finished books and interactions."""
    db = await get_db()

    # Get finished books with their dates
    cursor = await db.execute(
        """SELECT b.id, b.title, b.finished_at
        FROM books b
        WHERE b.status = 'finished' AND b.finished_at IS NOT NULL
        ORDER BY b.finished_at ASC"""
    )
    finished_books = list(await cursor.fetchall())

    if not finished_books:
        return ReadingPace(books_per_month=0.0)

    # Books per month: total / months since first finish
    first_finish = datetime.fromisoformat(finished_books[0]["finished_at"])
    now = datetime.now(UTC)
    months_elapsed = max((now - first_finish).days / 30.44, 1.0)
    books_per_month = round(len(finished_books) / months_elapsed, 1)

    # Average days per book: from start_reading interaction to finished_at
    days_list: list[float] = []
    for book in finished_books:
        cursor = await db.execute(
            """SELECT created_at FROM interactions
            WHERE book_id = ? AND interaction_type = 'start_reading'
            ORDER BY created_at ASC LIMIT 1""",
            (book["id"],),
        )
        start_row = await cursor.fetchone()
        if start_row and book["finished_at"]:
            start_dt = datetime.fromisoformat(start_row["created_at"])
            finish_dt = datetime.fromisoformat(book["finished_at"])
            days = max((finish_dt - start_dt).total_seconds() / 86400, 0.1)
            days_list.append(days)

    avg_days = round(sum(days_list) / len(days_list), 1) if days_list else None

    # Current book days: days since most recent book entered "reading" status
    cursor = await db.execute(
        """SELECT b.id, i.created_at FROM books b
        JOIN interactions i ON i.book_id = b.id
        WHERE b.status = 'reading' AND i.interaction_type = 'start_reading'
        ORDER BY i.created_at DESC LIMIT 1"""
    )
    current_row = await cursor.fetchone()
    current_book_days = None
    if current_row:
        started = datetime.fromisoformat(current_row["created_at"])
        current_book_days = (now - started).days

    return ReadingPace(
        books_per_month=books_per_month,
        avg_days_per_book=avg_days,
        current_book_days=current_book_days,
    )


async def get_leaderboard() -> PersonalLeaderboard:
    """Get personal best records."""
    db = await get_db()
    records: list[LeaderboardRecord] = []

    # 1. Longest streak (from streaks table)
    cursor = await db.execute("SELECT longest_streak FROM streaks WHERE id = 'default'")
    row = await cursor.fetchone()
    if row and row["longest_streak"]:
        records.append(
            LeaderboardRecord(
                category="Longest Streak",
                value=float(row["longest_streak"]),
            )
        )

    # 2. Most books in a month
    cursor = await db.execute(
        """SELECT strftime('%Y-%m', finished_at) as month, COUNT(*) as count
        FROM books WHERE status = 'finished' AND finished_at IS NOT NULL
        GROUP BY month ORDER BY count DESC LIMIT 1"""
    )
    row = await cursor.fetchone()
    if row:
        records.append(
            LeaderboardRecord(
                category="Most Books in a Month",
                value=float(row["count"]),
                achieved_date=row["month"] + "-01",
            )
        )

    # 3. Most diverse month (unique primary genres in a calendar month)
    cursor = await db.execute(
        """SELECT strftime('%Y-%m', b.finished_at) as month,
               COUNT(DISTINCT bt.tag) as genre_count
        FROM books b
        JOIN book_tags bt ON bt.book_id = b.id
        WHERE b.status = 'finished' AND b.finished_at IS NOT NULL
        GROUP BY month ORDER BY genre_count DESC LIMIT 1"""
    )
    row = await cursor.fetchone()
    if row:
        records.append(
            LeaderboardRecord(
                category="Most Diverse Month",
                value=float(row["genre_count"]),
                achieved_date=row["month"] + "-01",
            )
        )

    # 4. Fastest read (min days from start_reading to finish)
    cursor = await db.execute(
        """SELECT b.title, b.finished_at, i.created_at as started_at
        FROM books b
        JOIN interactions i ON i.book_id = b.id
        WHERE b.status = 'finished'
            AND b.finished_at IS NOT NULL
            AND i.interaction_type = 'start_reading'
        ORDER BY b.finished_at DESC"""
    )
    read_rows = list(await cursor.fetchall())
    fastest: tuple[float, str] | None = None
    for rr in read_rows:
        start_dt = datetime.fromisoformat(rr["started_at"])
        finish_dt = datetime.fromisoformat(rr["finished_at"])
        days = max((finish_dt - start_dt).total_seconds() / 86400, 0.1)
        if fastest is None or days < fastest[0]:
            fastest = (days, rr["title"])

    if fastest:
        records.append(
            LeaderboardRecord(
                category="Fastest Read",
                value=round(fastest[0], 1),
                book_title=fastest[1],
            )
        )

    return PersonalLeaderboard(records=records)
