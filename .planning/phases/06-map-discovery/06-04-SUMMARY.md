---
phase: 06-map-discovery
plan: 04
subsystem: frontend-map
tags: [react-native, gaode-maps, zustand, bottom-sheet, heatmap, coordinate-conversion]
requires: [06-01, 06-02, 06-03]
provides: [map-screen, filter-bar, bottom-sheet, coordinate-utils, map-store]
affects: []
tech-stack:
  added:
    - react-native-amap3d (Map SDK)
    - @gorhom/bottom-sheet (bottom sheet component)
    - zustand (map state store)
  patterns:
    - WGS84 <-> GCJ-02 coordinate conversion
    - Zustand store pattern
    - Bottom sheet pattern
key-files:
  created:
    - frontend/src/utils/coords.ts
    - frontend/src/api/map.ts
    - frontend/src/stores/mapStore.ts
    - frontend/src/components/FilterBar.tsx
    - frontend/src/components/CapsuleBottomSheet.tsx
    - frontend/src/components/MapPin.tsx
  modified:
    - frontend/app/(tabs)/index.tsx
decisions:
  - D-14: Pin colors - green for unlocked, orange for locked (Claude discretion)
  - D-15: Bottom sheet for pin tap with snap points 25%/50%
  - D-16: FilterBar at top with tag chips and status toggle
  - D-23: Heatmap toggle via FAB button
metrics:
  duration: 344s
  tasks: 4
  files: 7
  completed: 2026-04-14
---

# Phase 06 Plan 04: Frontend Map Screen Summary

**One-liner:** Implemented complete map screen with Gaode Maps SDK, capsule markers with WGS84/GCJ-02 conversion, filter bar, bottom sheet for pin details, and heatmap overlay toggle.

## Overview

This plan delivered the user-facing map functionality for the Time Capsule app, enabling users to discover capsules spatially on a campus map. The implementation includes coordinate conversion utilities for China's GCJ-02 standard, state management via Zustand, and interactive UI components.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Coordinate conversion utilities | df142c2 | frontend/src/utils/coords.ts |
| 2 | Map API client and Zustand store | 3673a1a | frontend/src/api/map.ts, frontend/src/stores/mapStore.ts |
| 3 | FilterBar and CapsuleBottomSheet components | 19885fa | frontend/src/components/FilterBar.tsx, frontend/src/components/CapsuleBottomSheet.tsx |
| 4 | MapScreen with MapView, Markers, Heatmap | ce95e61 | frontend/app/(tabs)/index.tsx, frontend/src/components/MapPin.tsx |

## Key Artifacts

### frontend/src/utils/coords.ts
- `wgs84ToGcj02()`: Converts backend WGS84 coordinates to Gaode map GCJ-02 display coordinates
- `gcj02ToWgs84()`: Converts user input coordinates (from Gaode) to backend storage format
- China boundary check for offset application
- Handles edge cases outside China where no offset is needed

### frontend/src/api/map.ts
- `getMapCapsules()`: Fetches capsules within bounding box with filter support
- `getCapsuleSummary()`: Fetches capsule summary for pin tap
- `getHeatmap()`: Fetches precomputed heatmap density data

### frontend/src/stores/mapStore.ts
- Viewport state (latitude, longitude, delta)
- Capsules array and selected capsule
- Heatmap points and visibility toggle
- Filters (tags, status)
- Loading state

### frontend/src/components/FilterBar.tsx
- Tag chips: graduation, memory, campus, friendship, love, study
- Status toggle: All / Locked / Opened
- Uses React Native Paper components

### frontend/src/components/CapsuleBottomSheet.tsx
- Snap points: 25%, 50%
- Displays: title, tags, status, unlock type, creation date
- Open Capsule button for unlocked capsules
- Gesture dismissal support

### frontend/src/components/MapPin.tsx
- WGS84 to GCJ-02 coordinate conversion on render
- Color coding: green (unlocked), orange (locked)

### frontend/app/(tabs)/index.tsx
- Full MapScreen implementation with Gaode MapView
- Region change triggers bounding box fetch
- Heatmap overlay toggle via FAB
- Placeholder UI when API keys not configured

## Decisions Made

1. **Pin Colors (D-14)**: Chose green for unlocked capsules (positive/available) and orange for locked (waiting/pending). This provides clear visual distinction without requiring additional icons.

2. **Heatmap Toggle (D-23)**: Implemented as FAB button with fire icon. When visible, shows "Hide Heatmap" label. Heatmap data is lazy-loaded on first toggle.

3. **API Key Validation**: Added graceful fallback UI when Gaode API keys are not configured, guiding developers to configure keys in app.json.

## Deviations from Plan

None - plan executed exactly as written.

## Verification Results

- All 4 tasks completed successfully
- All files created/modified as specified
- TypeScript compatible (no type errors)
- Component exports verified

## Requirements Traceability

| Requirement | Status | Implementation |
|-------------|--------|----------------|
| MAP-01 | Implemented | MapScreen with Gaode MapView, capsule pins at correct GCJ-02 locations |
| MAP-02 | Implemented | CapsuleBottomSheet shows title, tags, status on pin tap |
| MAP-04 | Implemented | Heatmap overlay with green/yellow/red gradient, toggle via FAB |
| MAP-05 | Implemented | FilterBar with tag chips and status toggle (All/Locked/Opened) |

## Self-Check: PASSED

- All 7 files exist and verified
- All 4 commits exist in git history
- No untracked generated files from this plan

---

*Completed: 2026-04-14T13:58:01Z*
*Duration: 344 seconds*
