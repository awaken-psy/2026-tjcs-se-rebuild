---
phase: 05-unlock-push
plan: 03
subsystem: api
tags: [apscheduler, cron, time-unlock, push-notification, sqlalchemy]

# Dependency graph
requires:
  - phase: 05-unlock-push/01
    provides: "Bookmark model for querying bookmarkers"
  - phase: 05-unlock-push/02
    provides: "BasePushService and get_push_service() for sending notifications"
provides:
  - "time_unlock_check service function for per-minute capsule unlock"
  - "APScheduler CronTrigger(minute='*') job registration in main.py"
affects: [05-unlock-push]

# Tech tracking
tech-stack:
  added: []
  patterns: [scheduled-cron-unlock, push-on-unlock]

key-files:
  created:
    - backend/app/services/unlock.py
  modified:
    - backend/app/main.py

key-decisions:
  - "Push notification uses single template for both creators and bookmarkers in same send_notification call"
  - "Exception handling wraps each capsule's push individually so one failure does not block others"

patterns-established:
  - "Cron unlock pattern: query -> batch update -> push notify per capsule"
  - "Scheduled job wrapper pattern: async def with AsyncSessionLocal context and exception logging"

requirements-completed: [UNLK-01, PUSH-01]

# Metrics
duration: 5min
completed: 2026-04-14
---

# Phase 5 Plan 03: Time-Triggered Unlock Service Summary

**APScheduler per-minute cron job that queries expired time-triggered capsules, updates status to unlocked, and pushes notifications to creators and bookmarkers**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-14T12:00:00Z
- **Completed:** 2026-04-14T12:05:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Created unlock.py service with time_unlock_check function implementing full D-04 through D-20 spec
- Registered CronTrigger(minute="*") job in APScheduler lifespan alongside existing daily_cleanup
- Push notifications sent to both capsule creator and all bookmarkers on unlock
- Push failures logged only, never blocking the unlock or scheduler

## Task Commits

Each task was committed atomically:

1. **Task 1: Create time unlock service** - `0d5dc2b` (feat)
2. **Task 2: Register APScheduler every-minute cron task** - `a968706` (feat)

## Files Created/Modified
- `backend/app/services/unlock.py` - Time-triggered unlock service with query, update, push logic
- `backend/app/main.py` - Added scheduled_time_unlock cron job with CronTrigger(minute="*")

## Decisions Made
- Push notification uses single send_notification call per capsule covering both creator and bookmarkers in one user_ids list, reducing API calls
- Each capsule's push is individually try/except wrapped so one failed push does not prevent other capsules from being notified

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Time-triggered unlock service complete and integrated into APScheduler
- Ready for location-triggered unlock or other downstream features that depend on capsule status changes

## Self-Check: PASSED

All files verified:
- FOUND: backend/app/services/unlock.py
- FOUND: backend/app/main.py
- FOUND: .planning/phases/05-unlock-push/05-03-SUMMARY.md
All commits verified:
- FOUND: 0d5dc2b
- FOUND: a968706

---
*Phase: 05-unlock-push*
*Completed: 2026-04-14*
