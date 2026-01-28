"""CRUD for ranking weights configuration."""

from app.database import get_db
from app.models.ranking import RankingConfig, RankingConfigUpdate


async def get_config() -> RankingConfig:
    """Read ranking config from DB. Returns defaults if row missing."""
    db = await get_db()
    cursor = await db.execute("SELECT * FROM ranking_config WHERE id = 'default'")
    row = await cursor.fetchone()
    if row is None:
        return RankingConfig()
    return RankingConfig(
        mood_match_weight=row["mood_match_weight"],
        recency_weight=row["recency_weight"],
        user_priority_weight=row["user_priority_weight"],
        tag_similarity_weight=row["tag_similarity_weight"],
        diversity_penalty_weight=row["diversity_penalty_weight"],
        half_life_days=row["half_life_days"],
    )


async def update_config(update: RankingConfigUpdate) -> RankingConfig:
    """Update ranking weights with normalization of additive weights."""
    current = await get_config()

    new_weights = {
        "mood_match_weight": (
            update.mood_match_weight
            if update.mood_match_weight is not None
            else current.mood_match_weight
        ),
        "recency_weight": (
            update.recency_weight
            if update.recency_weight is not None
            else current.recency_weight
        ),
        "user_priority_weight": (
            update.user_priority_weight
            if update.user_priority_weight is not None
            else current.user_priority_weight
        ),
        "tag_similarity_weight": (
            update.tag_similarity_weight
            if update.tag_similarity_weight is not None
            else current.tag_similarity_weight
        ),
        "diversity_penalty_weight": (
            update.diversity_penalty_weight
            if update.diversity_penalty_weight is not None
            else current.diversity_penalty_weight
        ),
    }

    # Normalize the four additive weights to sum to 1.0
    additive_keys = [
        "mood_match_weight",
        "recency_weight",
        "user_priority_weight",
        "tag_similarity_weight",
    ]
    total = sum(new_weights[k] for k in additive_keys)
    if total > 0:
        for k in additive_keys:
            new_weights[k] = new_weights[k] / total

    half_life = (
        update.half_life_days
        if update.half_life_days is not None
        else current.half_life_days
    )

    db = await get_db()
    await db.execute(
        """UPDATE ranking_config SET
            mood_match_weight = ?, recency_weight = ?,
            user_priority_weight = ?, tag_similarity_weight = ?,
            diversity_penalty_weight = ?, half_life_days = ?,
            updated_at = datetime('now')
        WHERE id = 'default'""",
        (
            new_weights["mood_match_weight"],
            new_weights["recency_weight"],
            new_weights["user_priority_weight"],
            new_weights["tag_similarity_weight"],
            new_weights["diversity_penalty_weight"],
            half_life,
        ),
    )
    await db.commit()

    return RankingConfig(
        **new_weights,
        half_life_days=half_life,
    )
