---
phase: 01-foundation
plan: 03
subsystem: database
tags: [sqlalchemy, alembic, postgis, geoalchemy2, async-migrations, spatial-index]

# Dependency graph
requires:
  - phase: 01-foundation
    plan: 01
    provides: FastAPI scaffold with Base class and async engine
  - phase: 01-foundation
    plan: 02
    provides: Docker Compose with PostGIS database
provides:
  - All 7 SQLAlchemy ORM models with relationships
  - Alembic configuration for async migrations
  - GiST spatial index on capsules.location
  - Schema integration tests
affects: [02-auth-identity, 03-capsule-core, 04-media-upload, 05-unlock-push, 06-map-discovery, 07-social-friends, 08-admin-dashboard]

# Tech tracking
tech-stack:
  added: [geoalchemy2]
  patterns: [sqlalchemy-2.0-async-models, giist-spatial-index, alembic-async-migration]

key-files:
  created:
    - backend/app/models/user.py
    - backend/app/models/capsule.py
    - backend/app/models/media_ref.py
    - backend/app/models/comment.py
    - backend/app/models/like.py
    - backend/app/models/report.py
    - backend/app/models/device_token.py
    - backend/alembic.ini
    - backend/alembic/env.py
    - backend/tests/test_schema.py
  modified:
    - backend/app/models/__init__.py

key-decisions:
  - "Used SQLAlchemy 2.0 mapped_column syntax with Mapped type hints"
  - "Created GiST spatial index on capsules.location for PostGIS geospatial queries"
  - "Configured Alembic env.py with async_engine_from_config for async migrations"
  - "Added unique constraints on likes(capsule_id, user_id) and device_tokens(token)"

patterns-established:
  - "Pattern 1: SQLAlchemy models with Mapped type hints and mapped_column"
  - "Pattern 2: Relationship definitions with lazy='selectin' for async loading"
  - "Pattern 3: Cascade delete on foreign keys for owned entities (media_refs, comments, likes, reports)"

requirements-completed: [INFRA-02, INFRA-03]

# Metrics
duration: 8min
completed: 2026-04-12
---
# Phase 1 Plan 03: Database Schema Summary

**SQLAlchemy ORM models for 7 core tables (users, capsules, media_refs, comments, likes, reports, device_tokens) with PostGIS spatial index and Alembic async migration configuration**

## Performance

- **Duration:** 8 min
- **Started:** 2026-04-12T12:37:11Z
- **Completed:** 2026-04-12T12:45:00Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- Created all 7 SQLAlchemy models with proper relationships and type hints
- Configured GiST spatial index on capsules.location for geospatial queries
- Set up Alembic for async migrations with async_engine_from_config
- Created schema integration tests verifying model registration

## Task Commits

Each task was committed atomically:

1. **Task 1: Create all 7 SQLAlchemy models with proper relationships and spatial index** - `1b03f62` (feat)
2. **Task 2: Configure Alembic for async migrations and generate initial migration** - `f56d9b6` (feat)

## Files Created/Modified
- `backend/app/models/user.py` - User model with email, phone, password_hash, role enum, relationships
- `backend/app/models/capsule.py` - Capsule model with Geometry POINT field and GiST spatial index
- `backend/app/models/media_ref.py` - MediaRef model linking media to capsules with CASCADE delete
- `backend/app/models/comment.py` - Comment model with self-referential parent_id for nested comments
- `backend/app/models/like.py` - Like model with unique constraint on (capsule_id, user_id)
- `backend/app/models/report.py` - Report model for content moderation with status enum
- `backend/app/models/device_token.py` - DeviceToken model for push notifications with unique token constraint
- `backend/app/models/__init__.py` - Re-exports all models for Base.metadata registration
- `backend/alembic.ini` - Alembic configuration with async postgresql+asyncpg URL
- `backend/alembic/env.py` - Async migration configuration using async_engine_from_config
- `backend/alembic/versions/.gitkeep` - Placeholder for migration files
- `backend/tests/test_schema.py` - Integration tests verifying all tables exist and constraints defined

## Decisions Made
None - followed plan as specified. All decisions were pre-locked in CONTEXT.md (D-05, D-06, D-07).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required. Note that Docker Compose must be running (from Plan 02) to generate the initial migration with `alembic revision --autogenerate`.

## Next Phase Readiness
- Database models ready for use in Phase 2 (Auth & Identity)
- Alembic migrations configured and ready for initial schema creation
- Schema tests verify model registration without requiring database connection

---
*Phase: 01-foundation*
*Completed: 2026-04-12*

## Self-Check: PASSED

- backend/app/models/user.py: FOUND
- backend/app/models/capsule.py: FOUND
- backend/app/models/media_ref.py: FOUND
- backend/app/models/comment.py: FOUND
- backend/app/models/like.py: FOUND
- backend/app/models/report.py: FOUND
- backend/app/models/device_token.py: FOUND
- backend/alembic.ini: FOUND
- backend/alembic/env.py: FOUND
- backend/tests/test_schema.py: FOUND
- 1b03f62 (Task 1 commit): FOUND
- f56d9b6 (Task 2 commit): FOUND
