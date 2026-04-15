# Roadmap: 时光胶囊·校园

## Overview

From empty directory to a working campus time capsule app. We build in layers that each deliver a coherent, verifiable capability: foundation first, then identity, then the capsule data model, then media richness, then the signature unlock mechanics, then spatial discovery on a map, then social layer, then admin oversight. Every phase ships something a user (or developer) can observe and verify. The core emotional loop -- bury, wait, open -- must work end-to-end by the end of Phase 5.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation** - Project scaffold, database, Docker, migrations, CI
- [x] **Phase 2: Auth & Identity** - User registration, login, JWT sessions, profile
- [x] **Phase 3: Capsule Core** - Create/edit/manage capsules with text, visibility, and state machine
- [x] **Phase 4: Media Upload** - Image upload via presigned URLs for capsules and avatars
- [x] **Phase 5: Unlock & Push** - Time-trigger and location-trigger unlocks with push notifications
- [x] **Phase 6: Map & Discovery** - Gaode Maps integration, capsule pins, timeline, heatmap, filters
- [x] **Phase 7: Social & Friends** - Likes, comments, bookmarks, reports, friend system, friends-only visibility
- [x] **Phase 8: Admin Dashboard** - Moderation queue, user management, statistics, action log
- [x] **Phase 9: Fix FRND-01 Media Access** - **Gap Closure** - Fix friends-only capsule media access
- [x] **Phase 10: Complete Phase 8 Verification** - **Gap Closure** - Verify admin dashboard requirements (completed 2026-04-15)
- [ ] **Phase 11: Update REQUIREMENTS.md** - **Gap Closure** - Update checkboxes for satisfied requirements

## Phase Details

### Phase 1: Foundation
**Goal**: Developers can run the full stack locally and deploy via Docker with a verified database schema
**Depends on**: Nothing (first phase)
**Requirements**: (infrastructure -- no functional requirements, but enables all)
**Success Criteria** (what must be TRUE):
  1. `docker compose up` starts FastAPI, PostgreSQL+PostGIS, and MinIO; health endpoints return 200
  2. Alembic can create and apply migrations against the async PostGIS database
  3. Initial schema (users, capsules, media_refs, comments, likes, reports, device_tokens tables) exists with spatial indexes
  4. FastAPI serves Swagger docs at `/docs` and connects to PostgreSQL via `postgresql+asyncpg://`
**Plans**: 4 plans

Plans:
- [x] 01-01-PLAN.md — FastAPI project scaffold with layered structure, config, and health endpoints
- [x] 01-02-PLAN.md — Docker Compose full stack (FastAPI + PostGIS + MinIO) and Dockerfile
- [x] 01-03-PLAN.md — SQLAlchemy models (7 tables) with spatial index and Alembic async migrations
- [x] 01-04-PLAN.md — GitHub Actions CI/CD pipeline and code style configuration (Black + Ruff + isort)

### Phase 2: Auth & Identity
**Goal**: Users can create accounts, authenticate securely, and manage their profiles
**Depends on**: Phase 1
**Requirements**: AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05, AUTH-06, AUTH-07, PROF-01, PROF-02, PROF-03
**Success Criteria** (what must be TRUE):
  1. User can register with email/password and with phone/SMS code, then log in with either method
  2. User session persists across app restarts via JWT stored in SecureStore, with automatic refresh token rotation
  3. User can log out from any screen and reset password via email link
  4. System distinguishes regular users and admins, enforcing role-based access on protected routes
  5. User can view and edit their display name, and view their capsule statistics and other users' public profiles
**Plans**: 3 plans

Plans:
- [x] 02-01-PLAN.md — Registration and login endpoints (email+phone, JWT cookies, SMS service)
- [x] 02-02-PLAN.md — Session management, logout, password reset, account lockout
- [x] 02-03-PLAN.md — User profiles and role-based access control

### Phase 3: Capsule Core
**Goal**: Users can create, edit, and manage text capsules with visibility and unlock conditions at GPS locations
**Depends on**: Phase 2
**Requirements**: CAPS-01, CAPS-02 (text only, images deferred to Phase 4), CAPS-03, CAPS-04, CAPS-05, CAPS-06, CAPS-07, MNG-01, MNG-02, MNG-03, MNG-04
**Success Criteria** (what must be TRUE):
  1. User can create a capsule at current GPS location (GCJ-02) with title, text content, tags, visibility setting, and unlock condition (time / location / none)
  2. User can set a geofence radius for location-triggered capsules (minimum 100m)
  3. User can save a capsule as draft and resume editing it later
  4. User can edit capsule content, tags, and visibility before unlock, and delete their own capsule (with confirmation)
  5. User can view access statistics for their capsules (views, likes, unlocks) and reply to comments on their capsules
**Plans**: 7 plans (6 feature + 1 gap closure)

Plans:
- [x] 03-01-PLAN.md — Model updates, Alembic migration, Pydantic schemas, service layer
- [x] 03-02-PLAN.md — Capsule CRUD API endpoints (create, get, update, publish, delete)
- [x] 03-03-PLAN.md — Statistics and view tracking with debounce (MNG-03)
- [x] 03-04-PLAN.md — CR-01: Fix PostgreSQL-specific pg_insert in stats.py (gap closure)
- [x] 03-05-PLAN.md — CR-02: Fix Geometry .split() in capsule.py (gap closure)
- [x] 03-06-PLAN.md — Warning fixes: pagination validation, decrement_likes zero guard (gap closure)
- [x] 03-07-PLAN.md — UAT gap fixes: verify_editable logic, test fixture isolation, error format, 409 status (gap closure)

### Phase 4: Media Upload
**Goal**: Users can attach images to capsules and upload avatars via presigned URL flow
**Depends on**: Phase 3
**Requirements**: CAPS-02 (image portion), PROF-01 (avatar upload portion)
**Success Criteria** (what must be TRUE):
  1. User can attach up to 9 JPEG/PNG images to a capsule via presigned PUT URLs; FastAPI never holds image bytes
  2. Images are compressed client-side (max 1920px, quality 0.7) before upload with a 5MB per-image server-side limit enforced
  3. User can upload and display an avatar image using the same presigned URL flow
  4. Capsule detail view displays all attached images in a gallery
**Plans**: 4 plans

Plans:
- [x] 04-01-PLAN.md — MinIO service layer with async wrappers and media schemas
- [x] 04-02-PLAN.md — Capsule media API (presign, confirm, list, delete, reorder, get-URL)
- [x] 04-03-PLAN.md — Avatar upload API (presign, confirm, User.avatar_url update)
- [x] 04-04-PLAN.md — Rate limiting, cascade delete, and daily cleanup scheduler

### Phase 5: Unlock & Push
**Goal**: Capsules unlock on schedule or at location, and users are notified -- the core emotional loop works end-to-end
**Depends on**: Phase 4
**Requirements**: UNLK-01, UNLK-02, UNLK-03, UNLK-04, UNLK-05, PUSH-01, PUSH-02, PUSH-03, PUSH-04
**Success Criteria** (what must be TRUE):
  1. Time-triggered capsules automatically unlock when the set date arrives (APScheduler cron job)
  2. Location-triggered capsules unlock when user enters the geofence radius (server-side ST_DWithin validation on checkin)
  3. User can view full content (text + images) of unlocked capsules
  4. User receives push notification via JPush when a capsule they created or follow is unlocked
  5. Core unlock loop works without push -- app checks unlock status on foreground and displays unlockable capsules nearby
**Plans**: 5 plans

Plans:
- [x] 05-01-PLAN.md -- Bookmark模型和数据库迁移
- [x] 05-02-PLAN.md -- PushService抽象类和Mock+JPush双实现
- [x] 05-03-PLAN.md -- 时间触发解锁APScheduler定时任务
- [x] 05-04-PLAN.md -- 地点触发解锁API(位置上报+ST_DWithin)
- [x] 05-05-PLAN.md -- 收藏API端点

### Phase 6: Map & Discovery
**Goal**: Users discover capsules spatially on a campus map and browse their own capsules in a timeline
**Depends on**: Phase 5
**Requirements**: MAP-01, MAP-02, MAP-03, MAP-04, MAP-05
**Success Criteria** (what must be TRUE):
  1. User can view a campus map (Gaode Maps SDK) with pins for nearby public capsules showing lock status
  2. User can tap a map pin to see capsule summary (title, tags, locked/unlocked status)
  3. User can browse their own capsules in a timeline view sorted by creation or unlock date
  4. User can view a heatmap overlay showing campus memory density distribution
  5. User can filter capsules on the map by tags and unlock status
**Plans**: 5 plans

Plans:
- [x] 06-01-PLAN.md -- Frontend infrastructure (Expo init, auth flow, navigation, API client)
- [x] 06-02-PLAN.md -- Backend map API (bounding box query, capsule summary, schemas, service)
- [x] 06-03-PLAN.md -- Backend heatmap service (APScheduler precomputation, cache)
- [x] 06-04-PLAN.md -- Frontend map view (MapView, Cluster, BottomSheet, FilterBar, Heatmap overlay)
- [x] 06-05-PLAN.md -- Frontend timeline (TimelineView, CapsuleCard, sort toggle, sort_by backend extension)

**UI hint**: yes

### Phase 7: Social & Friends
**Goal**: Users interact with public capsules and build a friend network for private sharing
**Depends on**: Phase 6
**Requirements**: SOCL-01, SOCL-02, SOCL-03, SOCL-04, SOCL-05, SOCL-06, SOCL-07, SOCL-08, FRND-01, FRND-02, FRND-03
**Success Criteria** (what must be TRUE):
  1. User can like, comment on, and collect/bookmark public unlocked capsules
  2. User can report a capsule for violating content policy
  3. User can send, accept, and reject friend requests, view their friend list, and remove friends
  4. Friends-only capsules are visible only to the creator's confirmed friends (on map as semi-transparent pins and in lists)
  5. Creator can change capsule visibility after creation
**Plans**: 7 plans
**UI hint**: yes

Plans:
- [x] 07-01-PLAN.md — User Profile API (SOCL-01)
- [x] 07-02-PLAN.md — User Search API (SOCL-02)
- [x] 07-03-PLAN.md — Report API (SOCL-04)
- [x] 07-04-PLAN.md — Friendship Model + API (SOCL-05~08)
- [x] 07-05-PLAN.md — Friends-Only Visibility Filtering (FRND-01~03)
- [x] 07-06-PLAN.md — Friends-Only Capsule Map Filter (FRND-04)
- [x] 07-07-PLAN.md — Friends Tab UI (SOCL-05~08)

### Phase 8: Admin Dashboard
**Goal**: Administrators can moderate content, manage users, and monitor system health
**Depends on**: Phase 7
**Requirements**: ADMN-01, ADMN-02, ADMN-03, ADMN-04, ADMN-05
**Success Criteria** (what must be TRUE):
  1. Admin can view and approve or reject pending public capsules in a moderation queue
  2. Admin can view and process user reports (dismiss or take action against reported capsules)
  3. Admin can view user list and ban or unban users
  4. Admin can view a system statistics dashboard (total users, capsules, daily active users, unlock events)
  5. Admin can view a moderation action log recording all administrative actions
**Plans**: 6 plans
**UI hint**: yes

Plans:
- [x] 08-01-PLAN.md — Admin dashboard infrastructure (layout, navigation, auth check)
- [x] 08-02-PLAN.md — Moderation queue page (pending capsules, approve/reject)
- [x] 08-03-PLAN.md — Reports moderation page (view reports, process with dialog)
- [x] 08-04-PLAN.md — Users management page (list, search, ban/unban)
- [x] 08-05-PLAN.md — Action logs page (pagination, filter by action type)
- [x] 08-06-PLAN.md — Statistics dashboard (charts, metrics, real-time data)

### Phase 9: Fix FRND-01 Media Access
**Goal**: Friends can view images on friends-only capsules
**Depends on**: Phase 7
**Requirements**: FRND-01
**Gap Closure**: Closes gap from audit - friends cannot view images on friends-only capsules (media.py:268 TODO)
**Success Criteria** (what must be TRUE):
  1. Friends can view attached images on friends-only capsules
  2. Non-friends receive 403 for friends-only capsule media
  3. Media access respects friendship status (pending requests don't grant access)
**Plans**: TBD

### Phase 10: Complete Phase 8 Verification
**Goal**: Verify all admin dashboard requirements are satisfied
**Depends on**: Phase 8, Phase 9
**Requirements**: ADMN-01, ADMN-02, ADMN-03, ADMN-04, ADMN-05
**Gap Closure**: Closes gaps from audit - Phase 8 incomplete (no VERIFICATION.md, all tests pending)
**Success Criteria** (what must be TRUE):
  1. VERIFICATION.md exists for Phase 8 with all ADMN requirements verified
  2. All 11 tests in 08-VALIDATION.md pass or are marked as passing
  3. Cross-phase integration Phase 7 → Phase 8 is verified (Friends → Admin)
**Plans**: TBD

### Phase 11: Update REQUIREMENTS.md
**Goal**: Update checkboxes for all satisfied requirements
**Depends on**: Phase 10
**Requirements**: AUTH-01~07, PROF-01~03, SOCL-05~08, FRND-02~03, MNG-01~04, PUSH-01~04
**Gap Closure**: Closes gaps from audit - 13 requirements satisfied but checkboxes not updated
**Success Criteria** (what must be TRUE):
  1. All satisfied requirements are checked off in REQUIREMENTS.md
  2. Traceability table status is updated to "Complete" for all satisfied requirements
  3. Coverage count at top of REQUIREMENTS.md reflects actual completion
**Plans**: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 4/4 | Completed | 2026-04-12 |
| 2. Auth & Identity | 3/3 | Completed | 2026-04-13 |
| 3. Capsule Core | 7/7 | Completed | 2026-04-13 |
| 4. Media Upload | 4/4 | Completed | 2026-04-13 |
| 5. Unlock & Push | 5/5 | Completed | 2026-04-13 |
| 6. Map & Discovery | 5/5 | Completed | 2026-04-14 |
| 7. Social & Friends | 7/7 | Completed | 2026-04-15 |
| 8. Admin Dashboard | 5/6 | Partial | 2026-04-16 (08-06 UI not executed) |
| 9. Fix FRND-01 Media Access | 1/1 | Completed | 2026-04-16 |
| 10. Complete Phase 8 Verification | 1/1 | Complete   | 2026-04-15 |
| 11. Update REQUIREMENTS.md | 0/0 | Pending |  |

## Backlog

### Phase 999.1: 401未认证直接跳转login页 (BACKLOG)

**Goal:** 当API返回401未认证错误时，前端应直接跳转到登录页面，而不是停留在当前页面或显示错误提示
**Requirements:** TBD
**Plans:** 1/1 plans complete

Plans:
- [ ] TBD (promote with /gsd-review-backlog when ready)
