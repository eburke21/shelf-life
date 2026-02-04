"""Milestone definitions and detection logic."""

MILESTONE_DEFINITIONS: dict[str, dict[str, str | int]] = {
    "streak_3": {
        "target": 3,
        "label": "Getting Started",
        "description": "Maintained a 3-day reading streak",
    },
    "streak_7": {
        "target": 7,
        "label": "Week Warrior",
        "description": "Maintained a 7-day reading streak",
    },
    "streak_14": {
        "target": 14,
        "label": "Fortnight Focus",
        "description": "Maintained a 14-day reading streak",
    },
    "streak_30": {
        "target": 30,
        "label": "Monthly Master",
        "description": "Maintained a 30-day reading streak",
    },
    "streak_100": {
        "target": 100,
        "label": "Century Reader",
        "description": "Maintained a 100-day reading streak",
    },
    "books_5": {
        "target": 5,
        "label": "Shelf Starter",
        "description": "Finished 5 books",
    },
    "books_10": {
        "target": 10,
        "label": "Double Digits",
        "description": "Finished 10 books",
    },
    "books_25": {
        "target": 25,
        "label": "Bookworm",
        "description": "Finished 25 books",
    },
    "genre_explorer": {
        "target": 5,
        "label": "Genre Explorer",
        "description": "Read books across 5 different genres",
    },
}


def check_milestones(
    current_streak: int,
    total_books: int,
    genre_count: int,
    achieved: set[str],
) -> list[str]:
    """Return list of newly achieved milestone types (not yet in `achieved` set)."""
    newly_achieved: list[str] = []

    for mtype, defn in MILESTONE_DEFINITIONS.items():
        if mtype in achieved:
            continue

        target = defn["target"]
        assert isinstance(target, int)

        if (
            (mtype.startswith("streak_") and current_streak >= target)
            or (mtype.startswith("books_") and total_books >= target)
            or (mtype == "genre_explorer" and genre_count >= target)
        ):
            newly_achieved.append(mtype)

    return newly_achieved
