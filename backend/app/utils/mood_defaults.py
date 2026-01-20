"""Static emoji-to-mood fallback map.

Used when Claude API is unavailable or returns invalid data.
Each emoji maps to a MoodVector with energy, valence, cognitive_load,
preferred_tags, and a summary describing the reading state.
"""

from __future__ import annotations

from typing import TypedDict


class MoodVectorDict(TypedDict):
    energy: float
    valence: float
    cognitive_load: float
    preferred_tags: list[str]
    summary: str


EMOJI_MOOD_MAP: dict[str, MoodVectorDict] = {
    "😊": {
        "energy": 0.5,
        "valence": 0.8,
        "cognitive_load": 0.3,
        "preferred_tags": ["fiction", "humor", "contemporary", "feel-good", "romance", "adventure"],
        "summary": "Happy and open — ready for something fun or uplifting",
    },
    "😤": {
        "energy": 0.3,
        "valence": -0.6,
        "cognitive_load": 0.8,
        "preferred_tags": ["short", "humor", "nature", "meditative", "essays", "poetry"],
        "summary": "Stressed and tense — wants something light and restorative",
    },
    "😴": {
        "energy": -0.8,
        "valence": 0.0,
        "cognitive_load": 0.1,
        "preferred_tags": ["cozy", "short", "fiction", "gentle", "romance", "fairy-tales"],
        "summary": "Exhausted — needs something easy and comforting",
    },
    "🤓": {
        "energy": 0.7,
        "valence": 0.4,
        "cognitive_load": 0.9,
        "preferred_tags": [
            "science",
            "philosophy",
            "history",
            "technology",
            "nonfiction",
            "essays",
        ],
        "summary": "Focused and intellectually hungry — craving a deep read",
    },
    "😢": {
        "energy": -0.3,
        "valence": -0.7,
        "cognitive_load": 0.3,
        "preferred_tags": ["memoir", "poetry", "literary-fiction", "comfort", "nature", "healing"],
        "summary": "Sad and low — wants something emotionally resonant or gently uplifting",
    },
    "🥳": {
        "energy": 0.9,
        "valence": 0.9,
        "cognitive_load": 0.2,
        "preferred_tags": ["adventure", "humor", "fantasy", "thriller", "page-turner", "fun"],
        "summary": "Celebratory and energized — ready for something exciting or playful",
    },
    "😌": {
        "energy": 0.0,
        "valence": 0.5,
        "cognitive_load": 0.1,
        "preferred_tags": ["meditative", "nature", "poetry", "philosophy", "memoir", "gentle"],
        "summary": "Calm and at peace — in the mood for something contemplative",
    },
    "🤯": {
        "energy": 0.6,
        "valence": -0.3,
        "cognitive_load": 1.0,
        "preferred_tags": ["short", "humor", "graphic-novel", "light", "cozy", "comfort"],
        "summary": "Overwhelmed and overstimulated — needs mental relief",
    },
    "😶": {
        "energy": -0.5,
        "valence": 0.0,
        "cognitive_load": 0.2,
        "preferred_tags": [
            "literary-fiction",
            "memoir",
            "quiet",
            "contemplative",
            "poetry",
            "nature",
        ],
        "summary": "Numb and detached — something introspective might reconnect",
    },
    "🔥": {
        "energy": 1.0,
        "valence": 0.6,
        "cognitive_load": 0.7,
        "preferred_tags": [
            "thriller",
            "science",
            "nonfiction",
            "business",
            "technology",
            "ambitious",
        ],
        "summary": "Energized and fired up — ready to tackle something ambitious",
    },
    "🌧️": {
        "energy": -0.2,
        "valence": -0.4,
        "cognitive_load": 0.3,
        "preferred_tags": [
            "literary-fiction",
            "poetry",
            "memoir",
            "atmospheric",
            "nature",
            "quiet",
        ],
        "summary": "Melancholy and reflective — drawn to something atmospheric or bittersweet",
    },
    "💪": {
        "energy": 0.8,
        "valence": 0.3,
        "cognitive_load": 0.8,
        "preferred_tags": [
            "self-help",
            "biography",
            "history",
            "science",
            "nonfiction",
            "philosophy",
        ],
        "summary": "Determined and driven — wants something challenging and rewarding",
    },
}

# Neutral fallback for unknown emojis
_NEUTRAL_MOOD: MoodVectorDict = {
    "energy": 0.0,
    "valence": 0.0,
    "cognitive_load": 0.5,
    "preferred_tags": ["fiction", "nonfiction", "essays", "memoir", "science"],
    "summary": "Neutral mood — open to any kind of reading",
}


def get_fallback_mood(emoji: str) -> MoodVectorDict:
    """Return a static mood vector for the given emoji, or a neutral default."""
    return EMOJI_MOOD_MAP.get(emoji, _NEUTRAL_MOOD)
