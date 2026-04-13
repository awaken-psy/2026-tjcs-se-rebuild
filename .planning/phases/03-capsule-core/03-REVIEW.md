---
phase: 03-capsule-core
reviewed: 2026-04-13T00:00:00Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - backend/app/models/capsule.py
  - backend/app/models/capsule_view.py
  - backend/app/schemas/capsule.py
  - backend/app/schemas/stats.py
  - backend/app/services/capsule.py
  - backend/app/services/stats.py
  - backend/app/api/v1/capsules.py
  - backend/app/api/v1/router.py
  - backend/app/models/__init__.py
  - backend/app/services/__init__.py
  - backend/tests/test_capsules.py
  - backend/tests/test_stats.py
  - backend/tests/conftest.py
  - backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-04-13T00:00:00Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

Reviewed all 14 source files in the Phase 03 capsule-core scope. Previous critical issues (CR-01 PostgreSQL-specific syntax, CR-02 location update logic) have been fixed. The codebase now demonstrates solid architecture with proper separation of concerns, comprehensive Pydantic validation, and correct use of SQLAlchemy async ORM patterns.

Two warnings and four info-level issues were identified in the current code state. No critical security vulnerabilities or logic errors were found.

## Warnings

### WR-01: In-memory pagination defeats database pagination purpose

**File:** `backend/app/api/v1/capsules.py:70-76`
**Issue:** `list_capsules_endpoint` calls `get_capsules_by_user` which fetches ALL capsules for the user from the database. The endpoint then performs pagination in Python memory by slicing `capsules[start:end]`. This loads the entire result set into memory before slicing, causing O(n) memory usage with n = total user capsules. For users with hundreds or thousands of capsules, this will degrade performance significantly and defeat the purpose of pagination.

**Fix:**
```python
# Option 1: Add database-level pagination to the service function
async def get_capsules_by_user(
    db: AsyncSession,
    user_id: int,
    status: CapsuleStatus | None = None,
    include_deleted: bool = False,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[Capsule], int]:
    """Return paginated capsules and total count."""
    # Query with offset/limit
    query = select(Capsule).where(Capsule.creator_id == user_id)
    if status:
        query = query.where(Capsule.status == status)
    if not include_deleted:
        query = query.where(Capsule.is_deleted == False)
    
    # Count query
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.execute(count_query)
    
    # Paginated query
    query = query.order_by(Capsule.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all()), total.scalar()
```

### WR-02: Potential timezone mismatch in debounce comparison

**File:** `backend/app/services/stats.py:32-41`
**Issue:** `record_view` uses `datetime.now(timezone.utc)` (timezone-aware UTC) for comparison against `CapsuleView.viewed_at` which is populated via `server_default=func.now()`. The behavior of `func.now()` depends on database engine and session timezone configuration. PostgreSQL `now()` returns a timestamp with the session's timezone setting, which may not match Python's explicit UTC. If the database returns a naive or differently-offset timestamp, the debounce comparison `CapsuleView.viewed_at >= cutoff` may produce incorrect results.

**Fix:**
```python
# Option 1: Use database-side time comparison with explicit timezone
cutoff = now - DEBOUNCE_WINDOW
result = await db.execute(
    select(CapsuleView.viewed_at)
    .where(CapsuleView.user_id == user_id)
    .where(CapsuleView.capsule_id == capsule_id)
    .where(CapsuleView.viewed_at >= cutoff)  # Compare Python-aware datetime with DB
)

# Option 2: Configure database session timezone to UTC explicitly
# In database.py: set timezone='UTC' in connection args

# Option 3: Store viewed_at with explicit timezone-aware datetime
view_record = CapsuleView(
    user_id=user_id,
    capsule_id=capsule_id,
    viewed_at=datetime.now(timezone.utc),  # Python-generated, consistent
)
```

## Info

### IN-01: Unused `selectinload` import

**File:** `backend/app/services/capsule.py:8`
**Issue:** `selectinload` is imported from `sqlalchemy.orm` but is not used anywhere in the service file. This is dead import that adds unnecessary namespace pollution.

**Fix:** Remove the unused import:
```python
# Remove this line from imports:
from sqlalchemy.orm import selectinload
```

### IN-02: Missing explicit index on `capsule_views.capsule_id`

**File:** `backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py`
**Issue:** The `capsule_views` table has a unique constraint on `(user_id, capsule_id)` which creates an composite index. While this index can support queries filtering by `capsule_id` alone (since it's a leading column in the composite index), an explicit single-column index would be cleaner for the `get_capsule_stats` query which retrieves the last viewed_at for a specific capsule.

**Fix:**
```python
# Add in upgrade():
op.create_index(
    "idx_capsule_views_capsule_id",
    "capsule_views",
    ["capsule_id"],
)

# Add in downgrade():
op.drop_index("idx_capsule_views_capsule_id", "capsule_views")
```

### IN-03: Missing ON DELETE CASCADE in migration

**File:** `backend/alembic/versions/a1b2c3d4e5f6_add_capsule_views_table.py:35-42`
**Issue:** Foreign key constraints don't specify `ondelete` behavior. If a user or capsule is hard-deleted, orphan records will remain in `capsule_views` or cause referential integrity errors depending on database settings. While the application uses soft delete for capsules, the foreign key should still specify the behavior for consistency with model relationships (e.g., `cascade="all, delete-orphan"` on relationships).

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

### IN-04: Unused test fixture `capsule_client`

**File:** `backend/tests/conftest.py:108-111`
**Issue:** The `capsule_client` fixture is defined but never used in any test file. It simply yields `auth_client` without creating any capsule, making it redundant with `auth_client`.

**Fix:** Either remove the unused fixture or implement it properly:
```python
# Option 1: Remove entirely
# Option 2: Implement properly:
@pytest.fixture
async def capsule_client(auth_client: AsyncClient) -> AsyncClient:
    """Client with a pre-created capsule."""
    await auth_client.post(
        "/api/v1/capsules",
        json={"title": "Fixture Capsule", "latitude": 0, "longitude": 0},
    )
    yield auth_client
```

---

## Previously Fixed Issues (Acknowledged)

The following issues from previous review have been verified as fixed:

- **CR-01 (PostgreSQL-specific pg_insert)**: Fixed. Now uses database-agnostic select-then-update pattern.
- **CR-02 (Location update AttributeError)**: Fixed. Now uses `func.ST_X/ST_Y` to extract coordinates.
- **WR-02 (datetime.utcnow deprecated)**: Fixed. Now uses `datetime.now(timezone.utc)`.
- **WR-03 (Missing pagination validation)**: Fixed. Now has `Query(1, ge=1, le=100)` constraints.
- **WR-05 (decrement_likes negative count)**: Fixed. Now guards with `current <= 0` check.
- **IN-02 (Import inside function)**: Fixed. `json` import moved to module level.

---

_Reviewed: 2026-04-13_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_