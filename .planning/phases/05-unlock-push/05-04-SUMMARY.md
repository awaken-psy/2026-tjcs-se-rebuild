---
phase: 05-unlock-push
plan: 04
subsystem: api
tags: [checkin, geofence, postgis, batch-unlock, rate-limit, push-notification]

# Dependency graph
requires:
  - phase: 05-01
    provides: "Bookmark model for querying bookmarkers"
  - phase: 05-02
    provides: "BasePushService and get_push_service() for sending notifications"
  - phase: 05-03
    provides: "time_unlock_check for cron-triggered unlock logic"
provides:
  - "POST /checkin: 30s rate-limited location check-in"
  - "POST /unlock/batch: geofence-verified batch unlock with push"
affects: [05-05]

# Tech tracking
tech-stack:
  added: [PostGIS, geoalchemy2]
  patterns: [location-trigger-unlock, geofence-radius]

key-files:
  created:
    - backend/app/schemas/unlock.py
    - backend/app/api/v1/checkin.py
  modified:
    - backend/app/api/v1/router.py

key-decisions:
  - "Checkin returns preview only (title+tags+distance) per D-24"
  - "Batch unlock sends notifications to both creator and bookmarkers"
  - "Push failures logged only, never block unlock per D-20"

key-metrics:
  tasks: 2
  commits: 2
  requirements: [UNLK-02, UNLK-05, PUSH-02, PUSH-04]
---

# Plan 04: Location-Triggered Unlock API

## Tasks

| # | Task | Commit | Status |
|---|------|--------|--------|
| 1 | Create unlock schemas | 1c56ca2 | ✓ |
| 2 | Create checkin and batch unlock API | f6437ce | ✓ |

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1c56ca2 | feat(05-04): add unlock schemas for checkin and batch unlock | Create CheckinRequest, CheckinResponse, UnlockableCapsulePreview, BatchUnlockRequest, BatchUnlockResponse, UnlockedCapsuleContent schemas |
| f6437ce | feat(05-04): add location checkin and batch unlock API | POST /checkin with 30s rate limit and 1km ST_DWithin; POST /unlock/batch with geofence verify |

## Success Criteria

- [x] POST /checkin returns 1km内可解锁胶囊预览列表
- [x] POST /checkin 有30秒限流保护
- [x] POST /unlock/batch 验证围栏后解锁并推送
- [x] time类型胶囊 unlock_at<=now 时可解锁
- [x] location类型胶囊需用户在 geofence_radius 内
- [x] none类型胶囊直接可解锁
- [x] 推送通知发送给创建者和收藏者
- [x] 解锁后返回完整胶囊内容

## Deviations

None — all must_haves honored.

## Self-Check

**Status:** PASSED

Wave 2 spot-checks:
- backend/app/services/unlock.py ✓ (05-03 service from worktree merge)
- backend/app/api/v1/checkin.py ✓ (05-04 checkin API)
- backend/app/schemas/unlock.py ✓ (05-04 schemas)
- backend/app/main.py ✓ (time unlock cron from 05-03)
- backend/app/api/v1/router.py ✓ (checkin_router registered)
- git log has commits for both 05-03 and 05-04 ✓
