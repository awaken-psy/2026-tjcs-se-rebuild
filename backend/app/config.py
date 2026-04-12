from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/timecapsule"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "timecapsule"
    MINIO_SECURE: bool = False

    # App
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    APP_NAME: str = "Time Capsule API"
    APP_VERSION: str = "1.0.0"


settings = Settings()
