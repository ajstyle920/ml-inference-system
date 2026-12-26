import os
from dotenv import load_dotenv

load_dotenv()


def get_required_env(name: str) -> str:
    """Read a setting that must exist. Stop the app at startup if it is missing."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. See .env.example"
        )
    return value


class Settings:
    PROJECT_NAME = "ML Inference System"

    # Secrets have no default values, because defaults in a public repo are not secret.
    API_KEY = get_required_env("API_KEY")
    JWT_SECRET_KEY = get_required_env("JWT_SECRET_KEY")
    ADMIN_USERNAME = get_required_env("ADMIN_USERNAME")
    ADMIN_PASSWORD = get_required_env("ADMIN_PASSWORD")

    JWT_ALGORITHM = "HS256"

    # Redis is optional: without it the API still works, only without caching.
    REDIS_URL = os.getenv("REDIS_URL")
    CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "3600"))

    MODEL_PATH = os.getenv("MODEL_PATH", "app/models/model.joblib")


settings = Settings()
