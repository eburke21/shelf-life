import logging

from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)

DEV_TOKEN = "dev-token"


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    shelflife_api_token: str = DEV_TOKEN
    database_url: str = "sqlite:///data/shelflife.db"
    log_level: str = "INFO"
    google_books_api_key: str = ""
    environment: str = "development"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()


def _verify_production_safety() -> None:
    """Refuse to run in production with the default dev token.

    Set ENVIRONMENT=production in the deployed environment; if SHELFLIFE_API_TOKEN
    is unset or still set to "dev-token", refuse to boot rather than expose an
    API to the world with a known token.
    """
    if settings.environment == "production" and settings.shelflife_api_token == DEV_TOKEN:
        raise RuntimeError(
            "Refusing to start: SHELFLIFE_API_TOKEN is unset (or still 'dev-token') "
            "while ENVIRONMENT=production. Generate a unique token and set the env var."
        )
    if settings.shelflife_api_token == DEV_TOKEN:
        logger.warning(
            "Using default 'dev-token' — fine for local dev, "
            "but set SHELFLIFE_API_TOKEN in any deployed environment."
        )


_verify_production_safety()
