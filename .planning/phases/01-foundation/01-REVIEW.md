---
phase: 01-foundation
reviewed: 2026-04-13T00:00:00Z
depth: standard
files_reviewed: 26
files_reviewed_list:
  - .github/workflows/ci.yml
  - backend/.env.example
  - backend/.gitignore
  - backend/alembic.ini
  - backend/alembic/env.py
  - backend/alembic/versions/f44d63c8a4df_initial_schema.py
  - backend/app/api/v1/health.py
  - backend/app/api/v1/router.py
  - backend/app/config.py
  - backend/app/database.py
  - backend/app/main.py
  - backend/app/models/__init__.py
  - backend/app/models/base.py
  - backend/app/models/capsule.py
  - backend/app/models/comment.py
  - backend/app/models/device_token.py
  - backend/app/models/like.py
  - backend/app/models/media_ref.py
  - backend/app/models/report.py
  - backend/app/models/user.py
  - backend/Dockerfile
  - backend/pyproject.toml
  - backend/tests/conftest.py
  - backend/tests/test_health.py
  - backend/tests/test_schema.py
  - docker-compose.yml
findings:
  critical: 1
  warning: 3
  info: 4
  total: 8
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-04-13T00:00:00Z
**Depth:** standard
**Files Reviewed:** 26
**Status:** issues_found

## Summary

Reviewed 26 files including FastAPI application setup, SQLAlchemy models, Alembic migrations, Docker configuration, CI workflow, and test files. The codebase demonstrates good foundational structure with proper async patterns, type hints, and test coverage. However, several security and configuration issues were identified that should be addressed before production deployment.

Key concerns:
- CORS is configured to allow all origins with credentials enabled (security risk)
- Default SECRET_KEY in production code defaults to a weak placeholder
- Missing index declarations on several foreign key columns
- Silent exception handling in health endpoint

## Critical Issues

### CR-01: CORS Configuration Allows All Origins with Credentials

**File:** `backend/app/main.py:15-21`
**Issue:** The CORS middleware is configured with `allow_origins=["*"]` combined with `allow_credentials=True`. This combination is a security vulnerability because it allows any website to make credentialed requests to the API, potentially leading to CSRF attacks and unauthorized data access. Browsers will actually reject this combination, but the intent shows a security anti-pattern.

**Fix:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS if hasattr(settings, 'ALLOWED_ORIGINS') else ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)
```

Add to `backend/app/config.py`:
```python
ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]  # Configure for production
```

## Warnings

### WR-01: Silent Exception Handling in Health Endpoint

**File:** `backend/app/api/v1/health.py:16-17`
**Issue:** The health check endpoint catches all exceptions silently with `except Exception: pass`. This masks database connection issues and makes debugging difficult. While health endpoints should not throw errors, logging the failure is essential for operations.

**Fix:**
```python
import logging

logger = logging.getLogger(__name__)

@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    db_status = "disconnected"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
    return {"status": "ok", "database": db_status}
```

### WR-02: Default SECRET_KEY in Production Code

**File:** `backend/app/config.py:23`
**Issue:** The `SECRET_KEY` has a default value of `"change-me-in-production"`. While this is acceptable for development, the application will start in production with this weak default if the environment variable is not set. This key is typically used for session signing, JWT tokens, and other security-critical operations.

**Fix:**
```python
from pydantic import field_validator

class Settings(BaseSettings):
    # ... existing fields ...
    SECRET_KEY: str

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        if v == "change-me-in-production" and info.data.get("DEBUG") is False:
            raise ValueError("SECRET_KEY must be changed from default in production")
        return v
```

Alternatively, remove the default and require explicit configuration:
```python
SECRET_KEY: str  # No default - must be set via environment
```

### WR-03: Missing Indexes on Foreign Key Columns

**File:** `backend/app/models/capsule.py:48-50`, `backend/app/models/comment.py:11-19`, `backend/app/models/like.py:11-15`, `backend/app/models/report.py:19-23`
**Issue:** Several foreign key columns lack database indexes. While PostgreSQL automatically creates indexes for primary keys and unique constraints, foreign keys do not get automatic indexes. Without indexes, queries involving joins or filtering by these columns (e.g., "get all capsules by user", "get all comments for capsule") will perform full table scans.

Missing indexes on:
- `capsules.creator_id` - queries for user's capsules
- `comments.capsule_id` - queries for capsule comments
- `comments.user_id` - queries for user's comments
- `comments.parent_id` - queries for comment replies
- `likes.capsule_id` - queries for capsule likes
- `likes.user_id` - queries for user's likes
- `reports.capsule_id` - queries for capsule reports
- `reports.reporter_id` - queries for user's reports

**Fix:**
Add indexes to the models. For example in `capsule.py`:
```python
__table_args__ = (
    Index("idx_capsules_location", location, postgresql_using="gist"),
    Index("idx_capsules_creator_id", creator_id),
)
```

Or in `comment.py`:
```python
__table_args__ = (
    Index("idx_comments_capsule_id", capsule_id),
    Index("idx_comments_user_id", user_id),
    Index("idx_comments_parent_id", parent_id),
)
```

## Info

### IN-01: Hardcoded Database URL in alembic.ini

**File:** `backend/alembic.ini:5`
**Issue:** The `sqlalchemy.url` is hardcoded in `alembic.ini`. This works for local development but may cause issues in different environments (CI, staging, production). The recommended approach is to use environment variable interpolation.

**Fix:**
In `alembic.ini`:
```ini
sqlalchemy.url = %(DATABASE_URL)s
```

In `alembic/env.py`, replace the URL before migrations:
```python
from app.config import settings
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
```

### IN-02: Test Files Not Checking Database Connectivity

**File:** `backend/tests/test_health.py:6-11`
**Issue:** The `test_health_returns_ok` test asserts that `data["database"]` exists but does not verify that it equals `"connected"`. This means the test would pass even if the database is unavailable, reducing test effectiveness.

**Fix:**
```python
@pytest.mark.asyncio
async def test_health_returns_ok(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected", "Database should be connected in test environment"
```

### IN-03: MinIO Healthcheck Requires curl

**File:** `docker-compose.yml:31`
**Issue:** The MinIO healthcheck uses `curl` command, but the `minio/minio:latest` image may not have curl installed. MinIO provides a native health endpoint that should be used instead.

**Fix:**
```yaml
healthcheck:
  test: ["CMD", "mc", "ready", "local"]
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 10s
```

Or use the MinIO health endpoint:
```yaml
healthcheck:
  test: ["CMD-SHELL", "wget -q -s http://localhost:9000/minio/health/live || exit 1"]
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 10s
```

### IN-04: Relationship Lazy Loading Strategy

**File:** `backend/app/models/capsule.py:56-59`, `backend/app/models/user.py:29-33`
**Issue:** All relationships use `lazy="selectin"` which eagerly loads related objects. While this prevents N+1 query problems, it may load unnecessary data in some cases. Consider using `lazy="raise"` in development to catch N+1 issues, or `lazy="noload"` by default with explicit `selectinload()` in queries that need the data.

**Suggestion:**
For production, `lazy="selectin"` is a reasonable default. Document that developers should be aware of the eager loading behavior when they only need to count relationships without fetching them.

---

_Reviewed: 2026-04-13T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
