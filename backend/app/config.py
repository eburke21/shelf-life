from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    shelflife_api_token: str = "dev-token"
    database_url: str = "sqlite:///data/shelflife.db"
    log_level: str = "INFO"
    google_books_api_key: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
