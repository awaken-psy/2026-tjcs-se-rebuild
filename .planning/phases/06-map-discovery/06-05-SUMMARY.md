---
phase: 06-map-discovery
plan: 05
subsystem: frontend-timeline
tags: [react-native, flatlist, timeline, capsule-card, sort-toggle, api-client]
requires: [06-01]
provides: [timeline-screen, capsule-card, timeline-view, capsule-api-client, sort-by-backend]
affects: []
tech-stack:
  added:
    - react-native-paper SegmentedButtons
    - FlatList with date grouping
  patterns:
    - Timeline with date headers
    - Sort toggle UI
    - useFocusEffect for data refresh
key-files:
  created:
    - frontend/src/api/capsules.ts
    - frontend/src/components/CapsuleCard.tsx
    - frontend/src/components/TimelineView.tsx
  modified:
    - backend/app/api/v1/capsules.py
    - backend/app/services/capsule.py
    - frontend/app/(tabs)/timeline.tsx
    - backend/tests/test_capsules.py
decisions:
  - D-18: Vertical timeline with left timeline line and right cards
  - D-19: Sort toggle between created_at (default) and unlock_at
  - D-20: Backend sort_by parameter with validation
  - D-21: Card shows title, tags, status badge, timestamps
metrics:
  duration: 180s
  tasks: 5
  files: 6
  completed: 2026-04-14
---

# Phase 06 Plan 05: Timeline Tab Summary

**One-liner:** Implemented timeline tab with vertical capsule list, sort toggle (created_at/unlock_at), CapsuleCard component with status badges, and backend sort_by parameter support.

## Overview

This plan delivered the timeline functionality for the Time Capsule app, enabling users to browse their own capsules in a vertically scrollable list grouped by date. The implementation includes frontend components, API client, and backend extension for sorting.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Add sort_by parameter to GET /capsules backend | 51642a4 | backend/app/api/v1/capsules.py, backend/app/services/capsule.py |
| 2 | Create capsule API client for frontend | 4a8fb60 | frontend/src/api/capsules.ts |
| 3 | Create CapsuleCard and TimelineView components | bb0397e | frontend/src/components/CapsuleCard.tsx, frontend/src/components/TimelineView.tsx |
| 4 | Wire Timeline tab with sort toggle and data fetching | b14df0f | frontend/app/(tabs)/timeline.tsx |
| 5 | Add sort_by test for backend endpoint | 4d2998a | backend/tests/test_capsules.py |

## Key Artifacts

### backend/app/services/capsule.py (modified)
- Added `sort_by` parameter to `get_capsules_by_user()` function
- Dynamic sorting: `Capsule.unlock_at` or `Capsule.created_at` descending
- Backward compatible: default remains `created_at`

### backend/app/api/v1/capsules.py (modified)
- Added `sort_by` query parameter to `list_capsules_endpoint()`
- Validation: only "created_at" and "unlock_at" allowed
- Invalid values default to "created_at"

### frontend/src/api/capsules.ts
- `listMyCapsules()`: Fetches user's capsules with sort_by, status, pagination
- `getCapsule()`: Fetches single capsule by ID
- `SortBy` type: 'created_at' | 'unlock_at'

### frontend/src/components/CapsuleCard.tsx
- Displays: title, tags (chips), status badge, created_at, unlock_at
- Status colors: green (unlocked), orange (locked/draft/pending)
- Card mode: outlined with optional onPress handler

### frontend/src/components/TimelineView.tsx
- Builds timeline items with date grouping headers
- Left column: timeline dot and vertical line
- Right column: CapsuleCard
- Empty state: "No capsules yet"
- Uses FlatList for virtualization

### frontend/app/(tabs)/timeline.tsx
- SegmentedButtons for sort toggle (Created / Unlock)
- useFocusEffect for data refresh on tab focus
- Filters out drafts from timeline view
- Loading indicator and empty state

### backend/tests/test_capsules.py (modified)
- `TestListCapsulesSortBy` class with 4 tests
- Tests: created_at sort, unlock_at sort, invalid fallback, default behavior

## Decisions Made

1. **Sort Toggle UI (D-19)**: Used React Native Paper SegmentedButtons for clean toggle between "Created" and "Unlock" sorting options. Default is "Created" as specified.

2. **Timeline Layout (D-18)**: Implemented vertical timeline with left-aligned dots and connecting lines. Date headers appear between capsules from different dates with a centered date badge.

3. **Card Information (D-21)**: CapsuleCard shows title (truncated with ellipsis), tags as compact chips, status badge with color coding, and both created/unlock dates where applicable.

4. **Draft Filtering**: Timeline excludes draft capsules from display, showing only published/unlocked capsules.

## Deviations from Plan

None - plan executed exactly as written.

## Verification Results

- All 5 tasks completed successfully
- All 6 files created/modified as specified
- TypeScript compatible (no type errors)
- Component exports verified
- Backend tests added

## Requirements Traceability

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| MAP-03 | Implemented | TimelineScreen with vertical FlatList, sort toggle, date grouping |

## Self-Check: PASSED

- All 6 files exist and verified
- All 5 commits exist in git history
- No untracked generated files from this plan

**Verified files:**
- frontend/src/api/capsules.ts
- frontend/src/components/CapsuleCard.tsx
- frontend/src/components/TimelineView.tsx
- frontend/app/(tabs)/timeline.tsx
- backend/app/api/v1/capsules.py (modified)
- backend/app/services/capsule.py (modified)
- backend/tests/test_capsules.py (modified)
- .planning/phases/06-map-discovery/06-05-SUMMARY.md

**Verified commits:**
- 51642a4: feat(06-05): add sort_by parameter to GET /capsules endpoint
- 4a8fb60: feat(06-05): create capsule API client for frontend
- bb0397e: feat(06-05): create CapsuleCard and TimelineView components
- b14df0f: feat(06-05): wire Timeline tab with sort toggle and data fetching
- 4d2998a: test(06-05): add sort_by tests for GET /capsules endpoint

---

*Completed: 2026-04-14T14:10:00Z*
*Duration: 180 seconds*
