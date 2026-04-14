---
phase: 06-map-discovery
plan: 03
subsystem: backend
tags: [heatmap, apscheduler, precomputation, density-grid]
dependency_graph:
  requires: [Capsule model, AsyncSessionLocal, APScheduler]
  provides: [compute_heatmap, get_heatmap_cache, initialize_heatmap]
  affects: [map.py heatmap endpoint]
tech-stack:
  added: []
  patterns: [APScheduler CronTrigger, threading.Lock, PostGIS ST_Y/X aggregation]
key-files:
  created:
    - backend/app/services/heatmap.py
  modified:
    - backend/app/main.py
decisions:
  - In-memory cache for heatmap data (Redis deferred to v2)
  - Grid cells ~100m x 100m using round(coordinate, 3)
  - Thread-safe cache using threading.Lock
metrics:
  duration: 5m
  completed_date: 2026-04-14T13:47:10Z
  files_changed: 2
  commits: 2
---

# Phase 6 Plan 3: Heatmap Precomputation Service Summary

## One-Liner

Implemented heatmap precomputation service with in-memory cache and APScheduler integration for O(1) heatmap API response.

## What Was Done

### Task 1: Create heatmap precomputation service

Created `backend/app/services/heatmap.py` with:

- **`compute_heatmap()`**: Aggregates published/unlocked capsules into ~100m grid cells using `round(ST_Y/X, 3)`, normalizes intensity to 0-1 range
- **`get_heatmap_cache()`**: Returns thread-safe copy of cached heatmap data
- **`initialize_heatmap()`**: Initializes cache on app startup

### Task 2: Register APScheduler heatmap job

Modified `backend/app/main.py` lifespan:

- Added `await initialize_heatmap()` call before `scheduler.start()`
- Registered `heatmap_compute` job with `CronTrigger(minute="*/5")` for 5-minute intervals

## Technical Details

### Grid Aggregation Query

```python
stmt = (
    select(
        func.round(func.ST_Y(Capsule.location), 3).label("grid_lat"),
        func.round(func.ST_X(Capsule.location), 3).label("grid_lng"),
        func.count(Capsule.id).label("count"),
    )
    .where(
        Capsule.is_deleted == False,
        Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked]),
    )
    .group_by("grid_lat", "grid_lng")
)
```

### Cache Structure

```python
_heatmap_cache = {
    "points": [{"lat": float, "lng": float, "intensity": float}],  # 0-1 normalized
    "updated_at": "2026-04-14T13:47:10Z",  # ISO format
    "total_count": 42,  # Total capsules in heatmap
}
```

## Verification Results

| Check | Status |
|-------|--------|
| heatmap.py exists | PASSED |
| compute_heatmap defined | PASSED |
| get_heatmap_cache defined | PASSED |
| initialize_heatmap defined | PASSED |
| heatmap_compute job registered | PASSED |
| initialize_heatmap called on startup | PASSED |

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None - all functionality implemented as specified.

## Threat Flags

None - implementation follows threat model (T-6-06, T-6-07 accepted).

## Self-Check: PASSED

- [x] `backend/app/services/heatmap.py` exists
- [x] `backend/app/main.py` contains heatmap_compute job
- [x] Commits created: 07e297c, 7792243
