from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/timecapsule"
    )

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_EXTERNAL_URL: str = "http://localhost:9000"  # Override in docker-compose for device access
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "timecapsule"
    MINIO_SECURE: bool = False

    # App
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    APP_NAME: str = "时光胶囊·校园 API"
    APP_VERSION: str = "1.5.0"

    # JWT Configuration
    JWT_SECRET_KEY: str = "change-me-jwt-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60  # D-06: 1 hour
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30  # D-06: 30 days

    # SMS Configuration
    SMS_PROVIDER: str = "mock"  # "mock" for dev, "alibaba" for prod
    ALIBABA_SMS_ACCESS_KEY: str = ""
    ALIBABA_SMS_ACCESS_SECRET: str = ""
    ALIBABA_SMS_SIGN_NAME: str = ""
    ALIBABA_SMS_TEMPLATE_CODE: str = ""

    # Email Configuration
    EMAIL_PROVIDER: str = "mock"  # "mock" for dev, "smtp" for prod
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USE_TLS: bool = True
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""

    # Push Configuration (per D-02)
    PUSH_PROVIDER: str = "mock"  # "mock" for dev, "jpush" for prod
    JPUSH_APP_KEY: str = ""
    JPUSH_MASTER_SECRET: str = ""


settings = Settings()
