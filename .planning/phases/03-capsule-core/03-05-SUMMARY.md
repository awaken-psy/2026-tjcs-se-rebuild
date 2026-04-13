---
phase: 03-capsule-core
plan: 05
subsystem: database
tags: [postgis, geoalchemy2, geometry, wktelement, st_x, st_y, datetime]

# Dependency graph
requires:
  - phase: 02-auth-identity
    provides: User authentication, database session management
provides:
  - CR-02 fix: Correct PostGIS Geometry handling in capsule service
  - WKTElement(srid=4326) pattern for location storage
  - ST_X/ST_Y database function pattern for coordinate extraction
affects: [capsule-core, location-features]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "WKTElement with srid=4326 for Geometry column consistency"
    - "ST_X/ST_Y database functions for coordinate extraction"
    - "datetime.now(timezone.utc) for timezone-aware timestamps"

key-files:
  created: []
  modified:
    - backend/app/services/capsule.py

key-decisions:
  - "Use WKTElement(srid=4326) for Geometry storage to match column type"
  - "Use PostGIS ST_Y/ST_X functions to extract lat/lng from Geometry"

patterns-established:
  - "Never call .split() on Geometry columns - use database functions"
  - "Always specify srid=4326 for geographic coordinates"

requirements-completed: []

# Metrics
duration: 5min
completed: 2026-04-13
---

# Phase 03 Plan 05: CR-02 Fix Summary

**Fix Geometry object .split() error by using PostGIS ST_X/ST_Y functions for coordinate extraction, and correct location storage format**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-13T15:00:50Z
- **Completed:** 2026-04-13T15:05:00Z
- **Tasks:** 1
- **Files modified:** 1

## Accomplishments
- Fixed CR-02 bug: replaced `.split()` on WKBElement with proper PostGIS coordinate extraction
- Fixed create_capsule() to store location as WKTElement(srid=4326) for type consistency
- Fixed update_capsule() to extract current coordinates using ST_Y/ST_X database functions
- Replaced deprecated `datetime.utcnow()` with `datetime.now(timezone.utc)`

## Task Commits

Each task was committed atomically:

1. **Task 1: Fix CR-02 location handling** - `32bd3bf` (fix)

## Files Created/Modified
- `backend/app/services/capsule.py` - Fixed Geometry handling with ST_X/ST_Y and WKTElement

## Decisions Made
- Use `WKTElement(f"POINT({lng} {lat})", srid=4326)` for both create and update operations to match the `Geometry("POINT", srid=4326)` column type
- Use `func.ST_Y(Capsule.location)` for latitude and `func.ST_X(Capsule.location)` for longitude extraction via database functions

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - straightforward bug fix.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Capsule service now correctly handles PostGIS Geometry types
- Location updates will no longer cause AttributeError on WKBElement
- Tests should pass with proper Geometry handling

---
*Phase: 03-capsule-core*
*Completed: 2026-04-13*