# Phase 3: Capsule Core - Research

**Researched:** 2026-04-13
**Domain:** Capsule CRUD, GPS/Geofence, State Machine, Soft Delete, Tags System
**Confidence:** HIGH

## Summary

Phase 3 implements the core capsule management functionality: creating capsules at GPS locations, managing draft/published state transitions, handling geofence radius validation, implementing soft delete, and tracking access statistics. The existing codebase has a solid foundation with the Capsule model already containing location (PostGIS Geometry), geofence_radius, unlock_type, visibility, and status fields. Key additions needed: elevation field, tags field, extended title/content limits, soft delete fields, and view/likes/unlocks counters.

**Primary recommendation:** Use ST_DWithin for geofence queries (index-friendly), implement status checks as simple field validation (no external state machine library needed), and store tags as PostgreSQL ARRAY for simplicity.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Auto-save + manual submit (drafts auto-save, user clicks "publish")
- **D-02:** Draft list separate from capsule list
- **D-03:** draft -> published: immediate conversion, no review
- **D-04:** pending status reserved for Phase 8 reports
- **D-05:** Reports can set capsule to pending for admin review
- **D-06:** draft -> published: immediate on user click
- **D-07:** published -> unlocked: automatic when time/location condition met (Phase 5)
- **D-08:** private capsules can be published (won't unlock for others)
- **D-09:** Minimum radius: 100m
- **D-10:** Maximum radius: 1000m
- **D-11:** User can set any radius in 100m-1000m range
- **D-12:** unlock_type="none" means immediately unlockable
- **D-13:** unlock_type="time" uses unlock_at field
- **D-14:** unlock_type="location" triggers on geofence entry (Phase 5)
- **D-15:** Private to public: immediate effect, no review
- **D-16:** Admin can review and remove content post-publication (Phase 8)
- **D-17:** Before unlock: all fields editable
- **D-18:** After unlock: all fields locked, 403 on edit
- **D-19:** Edit API must check status, return 403 if unlocked
- **D-20:** View count debounced (same user 1 min window)
- **D-21:** Likes and unlocks count: immediate update
- **D-22:** View count: 1-minute debounce per user
- **D-23:** Soft delete, 30-day retention
- **D-24:** Use is_deleted field for soft delete
- **D-25:** Phase 8 implements cleanup task for expired soft-deleted records
- **D-26:** Max 10 tags
- **D-27:** Provide preset tags (library, cafeteria, sports field, memories, graduation, etc.)
- **D-28:** User can choose presets or custom tags
- **D-29:** Title: 200 chars (migration from 100)
- **D-30:** Content: 2000 chars (migration from 1000)
- **D-31:** Store GPS (GCJ-02), elevation, geofence radius
- **D-32:** Add elevation field (migration)
- **D-33:** Allow multiple capsules at same GPS location

### Claude's Discretion
- Frontend coordinate conversion (WGS-84 to GCJ-02)
- Draft auto-save frequency (suggest 30 seconds)
- View count debounce: Redis cache or database timestamp

### Deferred Ideas (OUT OF SCOPE)
- Pending review workflow (Phase 8)
- Image upload (Phase 4)
- Unlock trigger logic (Phase 5)
- Map display (Phase 6)
- Social features (Phase 7)
- Admin review queue (Phase 8)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| CAPS-01 | Create capsule at GPS location (GCJ-02) | PostGIS POINT storage, existing location field |
| CAPS-02 | Text content (images deferred) | Content field, 2000 char limit |
| CAPS-03 | Set title and tags | Title field (200 char), tags ARRAY field |
| CAPS-04 | Set visibility (private/friends/public) | Existing Visibility enum |
| CAPS-05 | Set unlock condition (time/location/none) | Existing UnlockType enum, unlock_at field |
| CAPS-06 | Save as draft and resume | Draft status, auto-save pattern |
| CAPS-07 | Set geofence radius (min 100m) | Geofence_radius field, validation 100-1000m |
| MNG-01 | Edit before unlock | Status check pattern, 403 if unlocked |
| MNG-02 | Delete own capsule (soft delete) | is_deleted field, deleted_at field |
| MNG-03 | View access statistics | views_count, likes_count, unlocks_count fields |
| MNG-04 | Reply to comments | Deferred to Phase 7 (social features) |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.135.3 | API framework | [VERIFIED: pip show] Async, auto docs, established in project |
| SQLAlchemy | 2.0.49 | ORM | [VERIFIED: pip show] Async support, established in project |
| GeoAlchemy2 | 0.18.4 | Spatial queries | [VERIFIED: pip show] PostGIS integration, ST_DWithin support |
| Pydantic | 2.12.5 | Schema validation | [VERIFIED: pip show] Request/response validation |
| asyncpg | 0.30.0 | Async PostgreSQL | [VERIFIED: pyproject.toml] Required for async SQLAlchemy |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python-jose | 3.4.0 | JWT handling | Already used for auth tokens |
| Alembic | 1.14.0 | Migrations | Schema changes for capsule fields |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PostgreSQL ARRAY for tags | JSONB field | ARRAY simpler for string lists, JSONB better for complex nested data |
| Simple status field | python-transitions library | Overkill for 4 states with simple rules; field check sufficient |
| DB timestamp for debounce | Redis cache | Redis adds complexity; DB timestamp works for single-server deployment |

## Existing Codebase

### Reusable Assets (from Phase 1 & 2)

**Models:**
- `backend/app/models/capsule.py` - Capsule model with location (Geometry POINT), geofence_radius, unlock_type, unlock_at, visibility, status, creator_id
- `backend/app/models/user.py` - User model with relationships to capsules

**Auth Dependencies:**
- `backend/app/api/deps/auth.py` - `get_current_user` dependency, `require_role` factory
- `backend/app/services/auth.py` - JWT creation/validation, password hashing

**Schemas:**
- `backend/app/schemas/user.py` - UserResponse, UserPrivate, UserPublic, ProfileUpdate, ErrorResponse
- Pattern: `model_config = {"from_attributes": True}` for ORM mode

**API Patterns:**
- `backend/app/api/v1/auth.py` - Router pattern with prefix/tags, error response format
- `backend/app/api/v1/users.py` - CRUD pattern with auth dependency injection

**Database:**
- `backend/app/database.py` - AsyncSession, get_db dependency
- `backend/alembic/env.py` - Async migration support (needs `compare_type=True` for length changes)

**Tests:**
- `backend/tests/conftest.py` - Fixtures: `client`, `auth_client`, `admin_client`
- Test pattern: `pytest.mark.asyncio`, AsyncClient from httpx

### Established Patterns

```python
# Router pattern (from auth.py)
router = APIRouter(prefix="/auth", tags=["auth"])

# Dependency injection pattern
@router.post("/endpoint")
async def endpoint(
    body: RequestSchema,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResponseSchema:

# Error response pattern (D-17)
raise HTTPException(
    status_code=409,
    detail=ErrorResponse(
        detail="Resource already exists",
        code="RESOURCE_EXISTS",
        field="email",  # optional
    ).model_dump(),
)
```

## Database Schema Changes

### Required Migration

| Field | Current | Target | Action |
|-------|---------|--------|--------|
| title | String(100) | String(200) | ALTER COLUMN |
| content | String(1000) | String(2000) | ALTER COLUMN |
| elevation | - | Float (nullable) | ADD COLUMN |
| tags | - | ARRAY(String) or JSON | ADD COLUMN |
| is_deleted | - | Boolean (default False) | ADD COLUMN |
| deleted_at | - | DateTime (nullable) | ADD COLUMN |
| views_count | - | Integer (default 0) | ADD COLUMN |
| likes_count | - | Integer (default 0) | ADD COLUMN |
| unlocks_count | - | Integer (default 0) | ADD COLUMN |

### Alembic Configuration Update Required

**CRITICAL:** The current `alembic/env.py` does NOT have `compare_type=True`, so autogenerate will NOT detect String length changes. Add this to `do_run_migrations`:

```python
# In backend/alembic/env.py, line 91-95
def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
        compare_type=True,  # <-- ADD THIS to detect String length changes
    )
```

[CITED: eshlox.net/2017/08/06/alembic-migration-for-string-length-change]

### Migration Code Example

```python
# Generated migration for Phase 3
def upgrade() -> None:
    # Extend title from 100 to 200 chars
    op.alter_column(
        'capsules', 'title',
        existing_type=sa.String(100),
        type_=sa.String(200),
        existing_nullable=False,
    )
    # Extend content from 1000 to 2000 chars
    op.alter_column(
        'capsules', 'content',
        existing_type=sa.String(1000),
        type_=sa.String(2000),
        existing_nullable=True,
    )
    # Add elevation field (D-32)
    op.add_column('capsules', sa.Column('elevation', sa.Float(), nullable=True))
    # Add tags field (D-26-D-28)
    op.add_column('capsules', sa.Column('tags', sa.ARRAY(sa.String()), nullable=True))
    # Add soft delete fields (D-23-D-24)
    op.add_column('capsules', sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('capsules', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    # Add counter fields (D-20-D-22)
    op.add_column('capsules', sa.Column('views_count', sa.Integer(), server_default='0', nullable=False))
    op.add_column('capsules', sa.Column('likes_count', sa.Integer(), server_default='0', nullable=False))
    op.add_column('capsules', sa.Column('unlocks_count', sa.Integer(), server_default='0', nullable=False))
```

## Architecture Patterns

### Recommended Project Structure

```
backend/app/
├── api/
│   ├── deps/
│   │   └── auth.py          # get_current_user (existing)
│   └── v1/
│       ├── capsules.py      # NEW: capsule CRUD endpoints
│       └── router.py        # Include capsules router
├── models/
│   └── capsule.py           # UPDATE: add new fields
├── schemas/
│   └── capsule.py           # NEW: CapsuleCreate, CapsuleUpdate, CapsuleResponse
└── services/
    └── capsule.py           # NEW: business logic (ownership, status checks)
```

### Pattern 1: Status Check for Edit/Delete

**What:** Validate capsule is not unlocked before allowing edits
**When to use:** PATCH /capsules/{id}, DELETE /capsules/{id}

```python
# Source: CONTEXT.md D-17, D-18, D-19
async def verify_capsule_editable(capsule: Capsule) -> None:
    """Raise 403 if capsule is unlocked."""
    if capsule.status == CapsuleStatus.unlocked:
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Cannot edit unlocked capsule",
                code="CAPSULE_UNLOCKED",
            ).model_dump(),
        )
```

### Pattern 2: Ownership Verification

**What:** Verify current_user owns the capsule
**When to use:** All edit/delete operations

```python
# Source: Established pattern from Phase 2
async def verify_capsule_ownership(capsule: Capsule, user_id: int) -> None:
    """Raise 403 if user doesn't own capsule."""
    if capsule.creator_id != user_id:
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to modify this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )
```

### Pattern 3: Geofence Radius Validation

**What:** Validate radius is within 100-1000m range
**When to use:** POST /capsules, PATCH /capsules/{id}

```python
# Source: CONTEXT.md D-09, D-10, D-11
from pydantic import field_validator

class CapsuleCreate(BaseModel):
    geofence_radius: float = 100.0

    @field_validator("geofence_radius")
    @classmethod
    def validate_geofence_radius(cls, v: float) -> float:
        if v < 100 or v > 1000:
            raise ValueError("Geofence radius must be between 100m and 1000m")
        return v
```

### Pattern 4: ST_DWithin for Geofence Queries

**What:** Use PostGIS ST_DWithin for efficient radius queries
**When to use:** Phase 5 (location-triggered unlock), Phase 6 (nearby capsules)

```python
# Source: PostGIS docs, GeoAlchemy2 docs
from geoalchemy2 import functions as geo_func
from sqlalchemy import select

# Check if user is within geofence radius
async def is_within_geofence(
    db: AsyncSession,
    capsule_location: WKBElement,
    user_lat: float,
    user_lon: float,
    radius_meters: float,
) -> bool:
    """Check if user location is within capsule geofence."""
    user_point = geo_func.ST_SetSRID(
        geo_func.ST_MakePoint(user_lon, user_lat), 4326
    )
    # Use geography cast for meter-based distance
    result = await db.execute(
        select(
            geo_func.ST_DWithin(
                geo_func.ST_GeographyFromText(
                    geo_func.ST_AsText(capsule_location)
                ),
                geo_func.ST_GeographyFromText(
                    geo_func.ST_AsText(user_point)
                ),
                radius_meters,
            )
        )
    )
    return result.scalar()
```

[CITED: postgis.net/docs/ST_DWithin.html]

### Anti-Patterns to Avoid

- **ST_Distance for radius filtering:** ST_Distance computes distance for every row; ST_DWithin uses spatial index. [CITED: postgis.net/documentation/tips/st-dwithin/]
- **Simple equality on Geometry:** Always use spatial functions for geometry comparisons
- **Ignoring status checks:** Must check `status != unlocked` before any edit operation
- **Hard delete:** Use `is_deleted=True` + `deleted_at` for 30-day retention (D-23)

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Geofence distance check | Custom Haversine formula | PostGIS ST_DWithin | Index-friendly, accurate for geography type |
| State machine | python-transitions | Simple status field + if statements | 4 states with simple rules, no complex transitions |
| Coordinate validation | Regex on lat/lng | Pydantic validators with range checks | Built-in validation, clear error messages |
| Tag storage | Separate tags table | PostgreSQL ARRAY(String) | Simpler for max 10 string tags, no joins needed |

## Common Pitfalls

### Pitfall 1: Editing Unlocked Capsule
**What goes wrong:** User edits capsule after unlock, violates "time capsule" concept
**Why it happens:** Missing status check in edit endpoint
**How to avoid:** Always check `capsule.status != CapsuleStatus.unlocked` before allowing changes
**Warning signs:** PATCH returns 200 for unlocked capsules

### Pitfall 2: Geofence Radius in Wrong Units
**What goes wrong:** Using degrees instead of meters for radius calculation
**Why it happens:** SRID 4326 uses degrees, but radius is specified in meters
**How to avoid:** Cast to `geography` type when using ST_DWithin for meter-based distance
**Warning signs:** Geofence appears much smaller or larger than expected

### Pitfall 3: Alembic Not Detecting String Length Changes
**What goes wrong:** Running `alembic revision --autogenerate` produces empty migration
**Why it happens:** `compare_type=True` not set in env.py
**How to avoid:** Add `compare_type=True` to context.configure() in alembic/env.py
**Warning signs:** Autogenerate migration has no changes for String field modifications

### Pitfall 4: Missing Ownership Check
**What goes wrong:** User can delete another user's capsule
**Why it happens:** Forgot to verify `capsule.creator_id == current_user.id`
**How to avoid:** Always call ownership verification in edit/delete endpoints
**Warning signs:** DELETE returns 200 for capsules owned by other users

## Code Examples

### Capsule Create Schema

```python
# backend/app/schemas/capsule.py
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from app.models.capsule import CapsuleStatus, UnlockType, Visibility


class CapsuleCreate(BaseModel):
    """Schema for creating a new capsule."""

    title: str
    content: str | None = None
    latitude: float  # GCJ-02 coordinate
    longitude: float  # GCJ-02 coordinate
    elevation: float | None = None
    geofence_radius: float = 100.0
    tags: list[str] | None = None
    visibility: Visibility = Visibility.private
    unlock_type: UnlockType = UnlockType.none
    unlock_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if len(v) > 200:
            raise ValueError("Title must not exceed 200 characters")
        if len(v) < 1:
            raise ValueError("Title is required")
        return v

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 2000:
            raise ValueError("Content must not exceed 2000 characters")
        return v

    @field_validator("geofence_radius")
    @classmethod
    def validate_geofence_radius(cls, v: float) -> float:
        if v < 100 or v > 1000:
            raise ValueError("Geofence radius must be between 100m and 1000m")
        return v

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, v: list[str] | None) -> list[str] | None:
        if v is not None and len(v) > 10:
            raise ValueError("Maximum 10 tags allowed")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if v < -90 or v > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if v < -180 or v > 180:
            raise ValueError("Longitude must be between -180 and 180")
        return v
```

### Capsule Response Schema

```python
class CapsuleResponse(BaseModel):
    """Schema for capsule response."""

    id: int
    title: str
    content: str | None = None
    latitude: float  # Derived from location geometry
    longitude: float  # Derived from location geometry
    elevation: float | None = None
    geofence_radius: float
    tags: list[str] | None = None
    visibility: Visibility
    unlock_type: UnlockType
    unlock_at: datetime | None = None
    status: CapsuleStatus
    creator_id: int | None = None
    views_count: int = 0
    likes_count: int = 0
    unlocks_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}
```

### Capsule Service Layer

```python
# backend/app/services/capsule.py
from geoalchemy2 import WKBElement
from geoalchemy2 import functions as geo_func
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus
from app.schemas.capsule import CapsuleCreate, CapsuleUpdate


async def create_capsule(
    db: AsyncSession,
    user_id: int,
    data: CapsuleCreate,
) -> Capsule:
    """Create a new capsule with location."""
    # Create POINT geometry from lat/lng
    location = geo_func.ST_SetSRID(
        geo_func.ST_MakePoint(data.longitude, data.latitude),
        4326,
    )

    capsule = Capsule(
        title=data.title,
        content=data.content,
        location=location,
        elevation=data.elevation,
        geofence_radius=data.geofence_radius,
        tags=data.tags,
        visibility=data.visibility,
        unlock_type=data.unlock_type,
        unlock_at=data.unlock_at,
        status=CapsuleStatus.draft,
        creator_id=user_id,
    )

    db.add(capsule)
    await db.commit()
    await db.refresh(capsule)

    return capsule


async def get_capsule_by_id(
    db: AsyncSession,
    capsule_id: int,
    include_deleted: bool = False,
) -> Capsule | None:
    """Get capsule by ID, optionally including soft-deleted."""
    query = select(Capsule).where(Capsule.id == capsule_id)
    if not include_deleted:
        query = query.where(Capsule.is_deleted == False)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def verify_ownership(capsule: Capsule, user_id: int) -> bool:
    """Verify user owns the capsule."""
    return capsule.creator_id == user_id


async def verify_editable(capsule: Capsule) -> bool:
    """Verify capsule can be edited (not unlocked)."""
    return capsule.status != CapsuleStatus.unlocked
```

### Capsule API Endpoint

```python
# backend/app/api/v1/capsules.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.capsule import Capsule, CapsuleStatus
from app.models.user import User
from app.schemas.capsule import CapsuleCreate, CapsuleResponse, CapsuleUpdate
from app.schemas.user import ErrorResponse
from app.services.capsule import create_capsule, get_capsule_by_id, verify_editable, verify_ownership

router = APIRouter(prefix="/capsules", tags=["capsules"])


@router.post(
    "/",
    response_model=CapsuleResponse,
    status_code=201,
    responses={
        401: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
async def create_capsule_endpoint(
    body: CapsuleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Create a new capsule at current GPS location."""
    capsule = await create_capsule(db, current_user.id, body)
    return CapsuleResponse.model_validate(capsule)


@router.patch(
    "/{capsule_id}",
    response_model=CapsuleResponse,
    responses={
        403: {"model": ErrorResponse, "description": "Not owner or capsule unlocked"},
        404: {"model": ErrorResponse},
    },
)
async def update_capsule_endpoint(
    capsule_id: int,
    body: CapsuleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CapsuleResponse:
    """Update capsule. Only allowed before unlock."""
    capsule = await get_capsule_by_id(db, capsule_id)
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )

    # Verify ownership
    if not await verify_ownership(capsule, current_user.id):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Not authorized to modify this capsule",
                code="NOT_OWNER",
            ).model_dump(),
        )

    # Verify editable (D-17, D-18, D-19)
    if not await verify_editable(capsule):
        raise HTTPException(
            status_code=403,
            detail=ErrorResponse(
                detail="Cannot edit unlocked capsule",
                code="CAPSULE_UNLOCKED",
            ).model_dump(),
        )

    # Update fields
    if body.title is not None:
        capsule.title = body.title
    if body.content is not None:
        capsule.content = body.content
    # ... other fields

    await db.commit()
    await db.refresh(capsule)

    return CapsuleResponse.model_validate(capsule)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| ST_Distance for radius queries | ST_DWithin | PostGIS best practice | 10x+ faster with spatial index |
| Separate tags table | ARRAY field | PostgreSQL 9.4+ | Simpler queries for simple string lists |
| Hard delete | Soft delete with retention | Industry standard | Data recovery possible, audit trail |

**Deprecated/outdated:**
- Custom distance formulas: Use PostGIS functions instead
- Trigger-based state machines: Simple field checks sufficient for this use case

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | GCJ-02 coordinates can be stored directly as POINT(4326) | Architecture | Coordinate conversion may be needed for distance calculations |
| A2 | PostgreSQL ARRAY is sufficient for tags (vs JSONB) | Don't Hand-Roll | Complex tag queries would need JSONB |
| A3 | Database timestamp sufficient for view count debounce (vs Redis) | Standard Stack | Scale issues if many concurrent users |

## Open Questions (RESOLVED)

1. **GCJ-02 vs WGS-84 for Distance Calculations**
   - What we know: SRID 4326 stores WGS-84 coordinates; GCJ-02 is China's offset coordinate system
   - What's unclear: Whether distance calculations need WGS-84 conversion
   - Recommendation: Store as-is, distance error is small (<100m at city scale); document for frontend

2. **View Count Debounce Implementation**
   - What we know: 1-minute window per user (D-22)
   - What's unclear: Redis vs database timestamp approach
   - Recommendation: Database timestamp in `capsule_views` table (user_id, capsule_id, viewed_at); query for recent view before incrementing

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| PostgreSQL + PostGIS | Spatial queries | ✓ | 15.x (Docker) | - |
| FastAPI | API framework | ✓ | 0.135.3 | - |
| SQLAlchemy | ORM | ✓ | 2.0.49 | - |
| GeoAlchemy2 | Spatial functions | ✓ | 0.18.4 | - |
| Alembic | Migrations | ✓ | 1.14.0 | - |
| pytest | Testing | ✓ | 8.0.0+ | - |

**Missing dependencies with no fallback:**
- None

**Missing dependencies with fallback:**
- None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.0+ with pytest-asyncio |
| Config file | backend/pyproject.toml |
| Quick run command | `pytest tests/test_capsules.py -x` |
| Full suite command | `pytest backend/tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CAPS-01 | Create capsule at GPS | unit | `pytest tests/test_capsules.py::test_create_capsule -x` | Wave 0 |
| CAPS-02 | Text content validation | unit | `pytest tests/test_capsules.py::test_content_validation -x` | Wave 0 |
| CAPS-03 | Title and tags validation | unit | `pytest tests/test_capsules.py::test_title_tags_validation -x` | Wave 0 |
| CAPS-04 | Visibility options | unit | `pytest tests/test_capsules.py::test_visibility_options -x` | Wave 0 |
| CAPS-05 | Unlock conditions | unit | `pytest tests/test_capsules.py::test_unlock_conditions -x` | Wave 0 |
| CAPS-06 | Draft save/resume | unit | `pytest tests/test_capsules.py::test_draft_save_resume -x` | Wave 0 |
| CAPS-07 | Geofence radius validation | unit | `pytest tests/test_capsules.py::test_geofence_validation -x` | Wave 0 |
| MNG-01 | Edit before unlock | unit | `pytest tests/test_capsules.py::test_edit_before_unlock -x` | Wave 0 |
| MNG-02 | Soft delete | unit | `pytest tests/test_capsules.py::test_soft_delete -x` | Wave 0 |
| MNG-03 | Access statistics | unit | `pytest tests/test_capsules.py::test_statistics -x` | Wave 0 |
| MNG-04 | Reply to comments | integration | Deferred to Phase 7 | - |

### Sampling Rate
- **Per task commit:** `pytest tests/test_capsules.py -x`
- **Per wave merge:** `pytest backend/tests/ -v`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_capsules.py` - covers all Phase 3 requirements
- [ ] Update `backend/tests/conftest.py` - add capsule fixtures

*(Existing test infrastructure from Phase 2 provides: conftest.py with client fixtures, auth_client, admin_client)*

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | get_current_user dependency from Phase 2 |
| V3 Session Management | yes | JWT cookies from Phase 2 |
| V4 Access Control | yes | Ownership verification in capsule service |
| V5 Input Validation | yes | Pydantic validators in schemas |

### Known Threat Patterns for FastAPI + PostgreSQL

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection | Tampering | SQLAlchemy parameterized queries |
| Unauthorized access | Elevation | Ownership verification, role checks |
| Mass assignment | Tampering | Explicit schema fields (no **kwargs) |
| Input validation bypass | Tampering | Pydantic validators with strict types |

## Sources

### Primary (HIGH confidence)
- [PostGIS ST_DWithin Docs](https://postgis.net/docs/ST_DWithin.html) - spatial function reference
- [PostGIS Tips: Use ST_DWithin](https://postgis.net/documentation/tips/st-dwithin/) - performance guidance
- [GeoAlchemy2 Spatial Functions](https://geoalchemy-2.readthedocs.io/en/0.8.3/spatial_functions.html) - Python API for PostGIS

### Secondary (MEDIUM confidence)
- [Alembic String Length Migration](https://eshlox.net/2017/08/06/alembic-migration-for-string-length-change) - compare_type=True configuration
- [Stack Overflow: ST_DWithin vs ST_Distance](https://stackoverflow.com/questions/77023802/postgres-postgis-st-dwithin-and-radius) - performance comparison

### Tertiary (LOW confidence)
- None - all critical findings verified with primary sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - verified via pip show and pyproject.toml
- Architecture: HIGH - based on existing patterns in Phase 1 and 2
- Pitfalls: HIGH - based on PostGIS best practices and CONTEXT.md decisions

**Research date:** 2026-04-13
**Valid until:** 30 days (stable libraries, well-established patterns)

---

## RESEARCH COMPLETE

**Phase:** 3 - Capsule Core
**Confidence:** HIGH

### Key Findings
1. Capsule model exists with core fields; migration needed for elevation, tags, extended limits, soft delete, and counters
2. Alembic env.py needs `compare_type=True` to detect String length changes
3. Use ST_DWithin (not ST_Distance) for geofence queries - leverages spatial index
4. Simple status field check sufficient for edit locking; no state machine library needed
5. PostgreSQL ARRAY(String) recommended for tags (max 10, simple string list)
6. View count debounce: database timestamp approach (no Redis needed for single-server)
7. Ownership verification and status check patterns established from Phase 2

### File Created
`D:\timecapsule\2026-tjcs-se-rebuild\.planning\phases\03-capsule-core\03-RESEARCH.md`

### Confidence Assessment
| Area | Level | Reason |
|------|-------|--------|
| Standard Stack | HIGH | Verified package versions via pip |
| Architecture | HIGH | Based on established Phase 1/2 patterns |
| Pitfalls | HIGH | Documented with PostGIS best practices |
| Database Migration | HIGH | Alembic patterns documented with code examples |

### Open Questions (RESOLVED)
1. GCJ-02 vs WGS-84 for distance calculations - recommend store as-is, document for frontend
2. View count debounce - recommend database timestamp table approach

### Ready for Planning
Research complete. Planner can now create PLAN.md files.
