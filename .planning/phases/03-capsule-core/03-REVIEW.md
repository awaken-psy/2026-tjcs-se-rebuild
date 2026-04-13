---
phase: 03-capsule-core
reviewed: 2026-04-13T21:30:00Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py
  - backend/app/api/v1/capsules.py
  - backend/app/api/v1/router.py
  - backend/app/models/__init__.py
  - backend/app/models/capsule.py
  - backend/app/models/capsule_view.py
  - backend/app/schemas/capsule.py
  - backend/app/schemas/stats.py
  - backend/app/services/__init__.py
  - backend/app/services/capsule.py
  - backend/app/services/stats.py
  - backend/tests/conftest.py
  - backend/tests/test_capsules.py
  - backend/tests/test_stats.py
findings:
  critical: 2
  warning: 6
  info: 4
  total: 12
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-04-13T21:30:00Z
**Depth:** standard
**Files Reviewed:** 13
**Status:** issues_found

## Summary

Reviewed 13 files implementing the Capsule Core phase, including models, schemas, services, API endpoints, migrations, and tests. The implementation follows the D-XX requirements well overall, with good test coverage for the main functionality.

Two critical issues were found:
1. PostgreSQL-specific `pg_insert` syntax breaks SQLite dev environment
2. Location update logic in `update_capsule` will fail with AttributeError when geometry object is accessed

Several warnings address potential race conditions, deprecated API usage, and missing business logic validations.

## Critical Issues

### CR-01: PostgreSQL-Specific Syntax Breaks SQLite Dev Environment

**File:** `backend/app/services/stats.py:11, 51`
**Issue:** Uses `pg_insert` from `sqlalchemy.dialects.postgresql` which is PostgreSQL-specific. The code comments mention SQLite compatibility for development (e.g., capsule.py line 84: "PostgreSQL ARRAY stored as JSON string in SQLite dev"), but this PostgreSQL-only syntax will cause import or runtime errors on SQLite.

**Fix:**
```python
# Use a database-agnostic upsert pattern or conditional import
from sqlalchemy import insert
from sqlalchemy.dialects.postgresql import insert as pg_insert

async def record_view(db: AsyncSession, user_id: int, capsule_id: int) -> bool:
    # ... debounce check ...
    
    # Option 1: Use raw SQL with dialect detection
    # Option 2: Use try/except with INSERT then UPDATE on conflict
    # Option 3: Query first, then insert or update
    
    # Simple database-agnostic approach:
    existing = await db.execute(
        select(CapsuleView).where(
            CapsuleView.user_id == user_id,
            CapsuleView.capsule_id == capsule_id
        )
    )
    view = existing.scalar_one_or_none()
    if view:
        view.viewed_at = now
    else:
        view = CapsuleView(user_id=user_id, capsule_id=capsule_id, viewed_at=now)
        db.add(view)
    # Continue with increment...
```

### CR-02: Location Update Logic Will Fail on Geometry Object

**File:** `backend/app/services/capsule.py:111-117`
**Issue:** The code attempts to parse `capsule.location` as a string with `.split()` and `.replace()`, but `capsule.location` is a GeoAlchemy2 `Geometry` object (defined on line 37 of capsule.py as `Geometry("POINT", srid=4326)`). This will raise `AttributeError: 'WKBElement' object has no attribute 'split'` when updating a capsule with only latitude or only longitude.

**Fix:**
```python
async def update_capsule(db: AsyncSession, capsule: Capsule, data: CapsuleUpdate) -> Capsule:
    update_data = data.model_dump(exclude_unset=True)

    # Handle location update if provided
    if "latitude" in update_data or "longitude" in update_data:
        # Extract current coordinates using ST_X/ST_Y (same pattern as _build_response)
        current_lat = await db.execute(
            select(func.ST_Y(Capsule.location)).where(Capsule.id == capsule.id)
        )
        current_lng = await db.execute(
            select(func.ST_X(Capsule.location)).where(Capsule.id == capsule.id)
        )
        lat = update_data.pop("latitude", current_lat.scalar())
        lng = update_data.pop("longitude", current_lng.scalar())
        capsule.location = f"POINT({lng} {lat})"
    # ... rest of function
```

## Warnings

### WR-01: Race Condition in View Counting

**File:** `backend/app/services/stats.py:37-66`
**Issue:** The check-then-act pattern between the debounce check (lines 37-47) and the upsert/increment (lines 50-66) has a race condition. Two concurrent requests could both pass the debounce check before either upserts, leading to double-counting a single view.

**Fix:** Use a database-level lock or combine the operations into a single atomic transaction with `SELECT ... FOR UPDATE`, or rely on the unique constraint to handle duplicates and check the result.

### WR-02: datetime.utcnow() is Deprecated

**File:** `backend/app/services/capsule.py:128, 144, 157`
**Issue:** `datetime.utcnow()` is deprecated in Python 3.12+. Should use timezone-aware datetime.

**Fix:**
```python
from datetime import datetime, timezone

# Replace datetime.utcnow() with:
datetime.now(timezone.utc)
```

### WR-03: Missing Pagination Validation

**File:** `backend/app/api/v1/capsules.py:64-65`
**Issue:** `page` and `page_size` query parameters lack validation. Negative page values or excessively large `page_size` could cause issues.

**Fix:**
```python
from fastapi import Query

async def list_capsules_endpoint(
    status: CapsuleStatus | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    # ...
)
```

### WR-04: No Duplicate Like Prevention

**File:** `backend/app/api/v1/capsules.py:334-356`
**Issue:** The `like_capsule_endpoint` always increments the count, allowing users to spam likes and inflate the counter. There's no check if the user has already liked the capsule. The `decrement_likes` function exists but is never called from any endpoint.

**Fix:** Implement a `Like` model check (similar to `CapsuleView`) or add a toggle-like endpoint that checks if the user already liked.

### WR-05: decrement_likes Can Cause Negative Count

**File:** `backend/app/services/stats.py:84-94`
**Issue:** The function decrements `likes_count` without checking if it's already zero, potentially causing negative counts.

**Fix:**
```python
async def decrement_likes(db: AsyncSession, capsule_id: int) -> None:
    await db.execute(
        update(Capsule)
        .where(Capsule.id == capsule_id)
        .where(Capsule.likes_count > 0)  # Prevent negative counts
        .values(likes_count=Capsule.likes_count - 1)
    )
    await db.commit()
```

### WR-06: Missing ON DELETE Behavior in Migration

**File:** `backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py:35-42`
**Issue:** Foreign key constraints don't specify `ondelete` behavior. If a user or capsule is hard-deleted, orphan records will remain or cause referential integrity errors depending on database settings.

**Fix:**
```python
sa.ForeignKeyConstraint(
    ["user_id"],
    ["users.id"],
    ondelete="CASCADE",
),
sa.ForeignKeyConstraint(
    ["capsule_id"],
    ["capsules.id"],
    ondelete="CASCADE",
),
```

## Info

### IN-01: Missing Type Annotation Consistency

**File:** `backend/app/models/capsule_view.py:21`
**Issue:** `viewed_at` uses `mapped_column` directly instead of `Mapped[datetime]` type annotation pattern used in other models.

**Fix:**
```python
from datetime import datetime

viewed_at: Mapped[datetime] = mapped_column(
    DateTime, server_default=func.now(), nullable=False
)
```

### IN-02: Import Inside Function

**File:** `backend/app/api/v1/capsules.py:388`
**Issue:** The `json` module is imported inside the `_build_response` function instead of at module level. While this works, it's inconsistent with Python conventions.

**Fix:** Move `import json` to the top of the file with other imports.

### IN-03: Type Annotation Mismatch for Tags Field

**File:** `backend/app/models/capsule.py:82-84`
**Issue:** `tags` is typed as `Mapped[list[str] | None]` but the column type is `String`, not a JSON or ARRAY type. This type hint is misleading.

**Fix:** Either change the type hint to `Mapped[str | None]` with a comment that it stores JSON, or use a JSON column type for PostgreSQL.

### IN-04: Unused Test Fixture

**File:** `backend/tests/conftest.py:108-111`
**Issue:** The `capsule_client` fixture is defined but never used in any test file.

**Fix:** Either remove the unused fixture or use it in tests that need a pre-created capsule.

---

_Reviewed: 2026-04-13T21:30:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_