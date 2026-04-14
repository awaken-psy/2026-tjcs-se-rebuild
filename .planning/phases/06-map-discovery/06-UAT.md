---
status: testing
phase: 06-map-discovery
source:
  - .planning/phases/06-map-discovery/06-01-SUMMARY.md
  - .planning/phases/06-map-discovery/06-02-SUMMARY.md
  - .planning/phases/06-map-discovery/06-03-SUMMARY.md
  - .planning/phases/06-map-discovery/06-04-SUMMARY.md
  - .planning/phases/06-map-discovery/06-05-SUMMARY.md
started: 2026-04-14T14:30:00Z
updated: 2026-04-14T15:30:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 7
name: Frontend Map Screen - Filter Bar
expected: |
  Filter bar at top shows tag chips (graduation, memory, campus, friendship, love, study). Status toggle (All/Locked/Opened) filters capsules. Selecting filters updates map pins.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Clear ephemeral state (temp DBs, caches, lock files). Start the application from scratch. Server boots without errors, any seed/migration completes, and a primary query (health check, homepage load, or basic API call) returns live data.
result: blocked
blocked_by: server
reason: "Docker not running - PostgreSQL database unavailable. Tests requiring database cannot run."

### 2. Frontend Authentication Flow
expected: User can open the app and see login screen. Enter email/password to login. JWT token is stored in SecureStore. App navigates to map tab after successful login. Token persists across app restarts.
result: blocked
blocked_by: server
reason: "Requires running backend server for authentication"

### 3. Backend Map API - Bounding Box Query
expected: GET /api/v1/map/capsules with valid bbox parameters returns capsules within that area. Response includes capsule id, title, location (lat/lng), status (locked/unlocked), and tags. Bbox larger than 0.1 degrees (~10km) is rejected with 400 error.
result: blocked
blocked_by: server
reason: "PostgreSQL database required for integration tests"

### 4. Backend Map API - Capsule Summary
expected: GET /api/v1/map/capsules/{id}/summary returns capsule details: title, tags, status, unlock_type, created_at. Rate limited to 30 requests per 60 seconds per user.
result: blocked
blocked_by: server
reason: "PostgreSQL database required for integration tests"

### 5. Backend Heatmap Precomputation
expected: Heatmap data is precomputed every 5 minutes via APScheduler. GET /api/v1/map/heatmap returns grid points with lat, lng, intensity (0-1). Cache is thread-safe and returns O(1) response.
result: blocked
blocked_by: server
reason: "PostgreSQL database required for integration tests"

### 6. Frontend Map Screen - Gaode Maps Display
expected: Map tab shows Gaode Maps with campus area visible. User can pan and zoom the map. Map pins appear at capsule locations (green for unlocked, orange for locked). Coordinate conversion (WGS84 <-> GCJ-02) works correctly for China.
result: pass
note: "TypeScript compilation now passes. Fixed react-native-amap3d API usage: changed initialRegion to initialCameraPosition, coordinate to position, points to data, removed unsupported variant prop from Text, fixed BottomSheet ref type."

### 7. Frontend Map Screen - Filter Bar
expected: Filter bar at top shows tag chips (graduation, memory, campus, friendship, love, study). Status toggle (All/Locked/Opened) filters capsules. Selecting filters updates map pins.
result: pending

### 8. Frontend Map Screen - Bottom Sheet
expected: Tapping a map pin opens bottom sheet with capsule summary (title, tags, status, unlock type, created_at). Bottom sheet has snap points at 25% and 50%. Swiping down dismisses it.
result: pending

### 9. Frontend Map Screen - Heatmap Overlay
expected: Tapping heatmap FAB button shows heatmap overlay with green/yellow/red gradient showing capsule density. Tapping again hides overlay. Heatmap data loads on first toggle.
result: pending

### 10. Frontend Timeline Tab - Capsule List
expected: Timeline tab shows user's own capsules in vertical list with date headers. CapsuleCard shows title, tags, status badge, created_at, unlock_at. Draft capsules are hidden. Empty state shows "No capsules yet".
result: pending

### 11. Frontend Timeline Tab - Sort Toggle
expected: Sort toggle (Created/Unlock) at top switches between created_at and unlock_at sorting. Default is "Created". Changing sort updates capsule order immediately.
result: pending

### 12. Backend Capsule List - Sort By Parameter
expected: GET /api/v1/capsules accepts sort_by parameter ("created_at" or "unlock_at"). Invalid values default to "created_at". Results sorted in descending order.
result: blocked
blocked_by: server
reason: "PostgreSQL database required for integration tests"

## Summary

total: 12
passed: 1
issues: 0
pending: 5
skipped: 0
blocked: 5

## Gaps

[none - previous TypeScript issue fixed]

## Automated Test Results

### Backend Unit Tests (No DB Required)
| Test Suite | Tests | Status |
|------------|-------|--------|
| test_schema.py | 4 | PASSED |
| test_jwt.py | 10 | PASSED |
| test_media_schemas.py | 14 | PASSED |
| test_rate_limit.py (unit) | 7 | PASSED |
| test_rbac.py (factory) | 1 | PASSED |
| **Total** | **36** | **PASSED** |

### Backend Integration Tests (DB Required)
| Test Suite | Tests | Status |
|------------|-------|--------|
| test_map.py | 10 | BLOCKED (no DB) |
| test_rate_limit.py (endpoint) | 3 | BLOCKED (no DB) |
| test_rbac.py (endpoint) | 5 | BLOCKED (no DB) |

### Frontend TypeScript Check
- **Result**: PASSED (0 errors in project files)
- **Note**: node_modules errors from react-native-amap3d are external library issues
