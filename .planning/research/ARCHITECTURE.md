# Architecture Research

**Project:** 时光胶囊·校园 (Campus Time Capsule)
**Researched:** 2026-04-12
**Confidence:** HIGH (core patterns); MEDIUM (Gaode SDK geofence specifics)

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│                                                                 │
│  ┌───────────────────────┐    ┌──────────────────────────────┐  │
│  │   React Native App    │    │   Admin Web Dashboard        │  │
│  │   (Android + iOS)     │    │   (React + Vite, Web)        │  │
│  │                       │    │                              │  │
│  │  - Gaode Maps SDK     │    │  - Content moderation        │  │
│  │  - Background GPS     │    │  - User management           │  │
│  │  - Push notification  │    │  - Analytics                 │  │
│  │    receiver           │    │                              │  │
│  └──────────┬────────────┘    └──────────────┬───────────────┘  │
│             │ HTTPS/REST                      │ HTTPS/REST       │
└─────────────┼─────────────────────────────────┼─────────────────┘
              │                                 │
┌─────────────▼─────────────────────────────────▼─────────────────┐
│                      API GATEWAY LAYER                           │
│                                                                  │
│              FastAPI (single process, async)                     │
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ /auth    │ │/capsules │ │ /media   │ │  /admin          │   │
│  │ router   │ │ router   │ │ router   │ │  router          │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  APScheduler (in-process)                                │   │
│  │  - Polls DB every 60s for time-expired capsules          │   │
│  │  - Calls unlock_capsule() + push notification trigger    │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────┬─────────────────────────────────────┬────────────────┘
           │                                     │
    ┌──────▼──────┐                    ┌─────────▼──────────┐
    │ PostgreSQL  │                    │  Object Storage    │
    │ + PostGIS   │                    │  (Aliyun OSS /     │
    │             │                    │   MinIO local dev) │
    │ - capsules  │                    │                    │
    │ - users     │                    │  - capsule images  │
    │ - media_refs│                    │  - thumbnails      │
    │ - locations │                    │                    │
    └─────────────┘                    └────────────────────┘
           │
    ┌──────▼──────┐
    │  FCM/APNs   │
    │  (Firebase) │
    │             │
    │  Push notif │
    │  delivery   │
    └─────────────┘
```

---

## Component Definitions

### 1. React Native Mobile App

**Responsibility:** All user-facing features. Creates capsules, renders maps, polls location, receives push notifications.

**Owns:**
- Gaode Maps SDK rendering (map view, markers, heatmap)
- Foreground location polling loop (active geofence check)
- Local capsule state (React Query / Zustand cache)
- Push notification token registration (FCM token → POST /devices)

**Does NOT own:**
- Geofence truth (server validates and records the unlock event)
- Media bytes after upload (handed off to object storage)
- Unlock state persistence (server is source of truth)

**Communicates with:**
- FastAPI backend (REST over HTTPS, JWT in Authorization header)
- Object storage (presigned PUT URL for uploads, presigned GET URL for viewing)
- FCM (token registration only; delivery is server → FCM → device)

**Boundary rule:** The app proposes an unlock (sends GPS coordinates); the server confirms it. This prevents spoofed locations from trivially unlocking capsules.

---

### 2. Admin Web Dashboard

**Responsibility:** Content moderation, user management, system stats. Separate from the mobile app but consumes the same FastAPI backend.

**Owns:**
- Admin-scoped JWT session (role: admin)
- Moderation queue UI
- User ban/unban actions
- Dashboard metrics display

**Does NOT own:**
- Its own backend. It shares the FastAPI instance via `/admin/*` routes protected by role middleware.

**Implementation note:** Build as a separate React (Vite) SPA served as static files (nginx or FastAPI's StaticFiles mount). No separate backend process needed.

---

### 3. FastAPI Backend

**Responsibility:** Business logic, auth, unlock logic, push notification dispatch, spatial queries, scheduled jobs.

**Routers:**
| Router | Key Endpoints |
|--------|---------------|
| `/auth` | POST /register, POST /login, POST /refresh, GET /me |
| `/capsules` | CRUD, GET /nearby (PostGIS), POST /:id/checkin (geofence check) |
| `/media` | POST /presign (generate upload URL), POST /confirm (record after upload) |
| `/social` | POST /like, POST /comment, POST /report |
| `/admin` | GET /pending, POST /approve, GET /users, POST /ban |
| `/devices` | POST / (register FCM token), DELETE / (deregister) |

**Scheduler (APScheduler, in-process):**
- Job: `check_time_unlocks` — runs every 60 seconds
- Query: `SELECT id FROM capsules WHERE unlock_type='time' AND unlock_at <= NOW() AND status='locked'`
- For each result: set `status='unlocked'`, enqueue push notification

**Communicates with:**
- PostgreSQL + PostGIS (via SQLAlchemy async + GeoAlchemy2)
- Object storage (boto3-compatible client for presigned URL generation)
- FCM HTTP v1 API (for push notification dispatch)

---

### 4. PostgreSQL + PostGIS

**Responsibility:** Persistent storage of all application data. Spatial queries for geofence checking.

**Key spatial operations:**
- `ST_DWithin(capsule.location, ST_MakePoint(lon, lat)::geography, radius_meters)` — used in `/capsules/checkin` and `/capsules/nearby`
- Spatial index on `capsules.location` using `GIST`

**Boundary rule:** PostGIS owns the geofence computation. Neither the client nor the FastAPI application layer re-implements distance math. All geofence decisions flow through a single SQL function call.

---

### 5. Object Storage (Aliyun OSS in production, MinIO in local dev)

**Responsibility:** Binary media files (JPEG images). FastAPI never holds image bytes in memory.

**Upload flow:** presigned PUT → client uploads directly → client confirms → FastAPI records `media_refs`.

**Why Aliyun OSS over AWS S3 for production:** Huawei Cloud/Aliyun infrastructure is specified in PROJECT.md. Aliyun OSS has S3-compatible API, so switching from MinIO (local) to OSS (prod) requires only an endpoint/credential swap in environment config.

---

### 6. Firebase Cloud Messaging (FCM)

**Responsibility:** Deliver push notifications to Android and iOS devices.

**Boundary rule:** FastAPI calls FCM's HTTP v1 API directly when an unlock event occurs. The mobile app only registers its FCM token on startup. FCM handles platform routing (FCM for Android, APNs tunneling for iOS).

---

## Key Architecture Decisions

### Decision 1: Geofence Check — Hybrid (Client-Triggered, Server-Validated)

**Recommendation: Client polls location, sends coordinates to server; server does the spatial query.**

**Reasoning:**

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| Pure client-side (Gaode SDK geofence API) | Low latency, works offline | No server record of unlock, spoofable, no push trigger | Rejected |
| Pure server-side polling (server polls device location) | Authoritative | Requires constant location stream, battery drain, server cost | Rejected |
| **Hybrid: client triggers checkin, server validates** | Authoritative unlock record, no constant stream, server controls unlock logic | Slight latency (1 round-trip) | **Selected** |

**Implementation:**
1. Mobile app uses `react-native-background-geolocation` (paid) or Gaode SDK's `AMapLocationManager` to monitor GPS in the foreground.
2. When app is in foreground on the map screen, client calls `POST /capsules/{id}/checkin` with `{lat, lon}`.
3. Server runs `ST_DWithin` — if within radius, flips `status='unlocked'`, returns unlocked capsule content, triggers push notification.
4. Background geofence: use Gaode SDK's native geofence API (`AMapGeoFenceManager`) to wake the app when user enters a radius. On wake, app calls the checkin endpoint. This handles background + killed-app scenarios.

**Background geofence note (MEDIUM confidence):** Gaode SDK (`AMapGeoFenceManager`) supports background region monitoring on both Android and iOS through `react-native-amap-geolocation`. The exact React Native binding quality varies by library; `expo-gaode-map` (TomWq, 2025) appears most current. Validate this during the geofence implementation phase.

---

### Decision 2: Time-Based Unlock — APScheduler (In-Process), Not Celery

**Recommendation: APScheduler running inside the FastAPI process.**

**Reasoning:** Celery adds operational complexity (Redis or RabbitMQ broker, separate worker process, separate Celery Beat process). For this project (solo dev, course deadline, ≤500 concurrent users), APScheduler is sufficient. The time-unlock job is a simple periodic DB poll — not CPU-intensive, not distributed.

**Configuration:**
```
Scheduler: AsyncIOScheduler (APScheduler 3.x)
Job: check_time_unlocks
Trigger: IntervalTrigger(seconds=60)
Job store: SQLAlchemyJobStore (same PostgreSQL) — survives restarts
```

**Fallback:** If jobs fall behind, APScheduler's `coalesce=True` prevents duplicate firings after a restart.

---

### Decision 3: Media Storage — Presigned URL Pattern

**Recommendation: Client uploads directly to object storage using presigned PUT URLs. FastAPI never proxies image bytes.**

**Flow:**
1. Client: `POST /media/presign` → receives `{upload_url, object_key, expires_in}`
2. Client: HTTP PUT to `upload_url` (direct to OSS/MinIO)
3. Client: `POST /media/confirm` with `{object_key, capsule_id}` → server writes `media_refs` record
4. On read: `GET /capsules/{id}` returns `media_refs` with presigned GET URLs (valid 1 hour)

**Why:** Routing 9 images × N concurrent users through FastAPI would saturate server memory and bandwidth. Direct-to-storage upload is the production standard for this pattern.

**Storage structure:** `capsules/{capsule_uuid}/{1..9}.jpg` — deterministic paths, easy to delete on capsule deletion.

---

### Decision 4: Admin Dashboard — Same FastAPI, Separate SPA

**Recommendation: Admin web dashboard is a Vite+React SPA that shares the FastAPI backend. No separate backend service.**

**Reasoning:** Admin features (moderation, user management, stats) are CRUD operations on the same database. Duplicating a backend for admin adds zero value at this project scale. Role-based middleware (`Depends(require_admin_role)`) gates all `/admin/*` routes.

**Deployment:** Admin SPA served as static files from nginx (same Docker Compose stack). FastAPI serves API only.

---

### Decision 5: Auth — JWT with Refresh Tokens

**Recommendation: Short-lived access tokens (15 min) + long-lived refresh tokens (30 days) stored in PostgreSQL.**

**Why store refresh tokens in DB:** Enables server-side revocation (user ban, logout all devices). For a campus app with moderation requirements, this is essential.

**Flow:** Login → `{access_token, refresh_token}`. Mobile stores both in Keychain/Keystore. On 401, auto-call `/auth/refresh`.

---

## Data Flow

### Capsule Creation Flow

```
User fills form + picks location on map
       │
       ▼
[RN App] POST /media/presign (for each image)
       │  ← {upload_url, object_key}
       ▼
[RN App] PUT {upload_url} (direct to OSS, repeat per image)
       │
       ▼
[RN App] POST /capsules
         body: {title, content, lat, lon, unlock_type, unlock_at,
                unlock_radius, visibility, media_keys: [...]}
       │
       ▼
[FastAPI] Validates, creates capsule row (status='locked'),
          creates media_refs rows, returns capsule_id
       │
       ▼
[DB] capsule row + media_refs rows committed
```

---

### Location-Based Unlock Flow

```
[RN App] GPS position update received (foreground polling OR
         Gaode background geofence wake)
       │
       ▼
[RN App] POST /capsules/{id}/checkin  {lat, lon}
       │
       ▼
[FastAPI] SELECT * FROM capsules
          WHERE id = {id}
          AND ST_DWithin(location,
                ST_MakePoint({lon},{lat})::geography,
                unlock_radius_meters)
          AND status = 'locked'
       │
  ┌────┴─────┐
  │ In range │
  └────┬─────┘
       ▼
[FastAPI] UPDATE capsules SET status='unlocked',
          unlocked_at=NOW() WHERE id={id}
       │
       ▼
[FastAPI] Fetch FCM token for user,
          POST to FCM HTTP v1 API
       │
       ▼
[FCM] Delivers push notification to device
       │
       ▼
[RN App] Receives notification → navigates to capsule detail
```

---

### Time-Based Unlock Flow

```
[APScheduler] Fires every 60 seconds
       │
       ▼
[FastAPI] SELECT id, user_id FROM capsules
          WHERE unlock_type='time'
          AND unlock_at <= NOW()
          AND status='locked'
       │
       ▼ (for each result)
[FastAPI] UPDATE status='unlocked'
       │
       ▼
[FastAPI] Fetch FCM tokens for user → POST to FCM
       │
       ▼
[FCM] Push notification delivered
```

---

### Media Retrieval Flow

```
[RN App] GET /capsules/{id}
       │
       ▼
[FastAPI] Query capsule + media_refs,
          generate presigned GET URLs (TTL: 1 hour)
          for each object_key
       │
       ▼
[RN App] Receives capsule JSON with {presigned_urls: [...]}
       │
       ▼
[RN App] Image components load directly from OSS
         (FastAPI not in image delivery path)
```

---

## Suggested Build Order

The dependency graph drives the order. Each layer depends on the layer below it.

```
Phase 1: Foundation
├── PostgreSQL schema (users, capsules, media_refs, devices)
├── PostGIS extension + spatial index
├── FastAPI project scaffold (routers, middleware, config)
└── Docker Compose (postgres, app, nginx)

Phase 2: Auth
├── POST /auth/register + /login (bcrypt + JWT)
├── Refresh token flow
└── Role middleware (user / admin)

    Reason: Every subsequent feature needs auth. Build this first,
    do not revisit.

Phase 3: Capsule Core (no unlock logic yet)
├── POST /capsules (create, status='locked')
├── GET /capsules (list own capsules)
├── GET /capsules/{id} (detail)
└── GET /capsules/nearby (PostGIS ST_DWithin for map view)

    Reason: Capsule CRUD is the data foundation. Unlock logic
    is a state machine on top of this — build the state first.

Phase 4: Media Storage
├── POST /media/presign
├── POST /media/confirm
├── Presigned GET URL generation on capsule detail
└── Object storage config (MinIO locally, OSS env-swap for prod)

    Reason: Needed before UI can show real capsule content.
    Isolating this as its own phase keeps Phase 3 unblocked.

Phase 5: Unlock Logic
├── Time unlock: APScheduler job, poll + update
├── Location unlock: POST /capsules/{id}/checkin + ST_DWithin
├── Push notification: FCM token registration + dispatch
└── Device table CRUD

    Reason: Depends on capsule model (Phase 3) and is the
    core product value. Both unlock types share the same
    "update status + fire push" path — build together.

Phase 6: Gaode Maps Integration (Mobile)
├── Map screen with capsule markers
├── Capsule creation with GPS pin drop
├── Background geofence wake (Gaode SDK AMapGeoFenceManager)
└── Checkin call on geofence entry

    Reason: Depends on all backend unlock endpoints being
    stable. Map integration is a client-side concern and
    can iterate rapidly once the API is frozen.

Phase 7: Social Features
├── POST /social/like, /comment, /report
├── Comment list on capsule detail
└── Report queue (feeds admin)

    Reason: Not blocking any core flow. Add after unlock
    loop is fully working.

Phase 8: Admin Dashboard
├── Vite+React SPA scaffold
├── /admin routes in FastAPI (pending capsules, reports, users)
├── Moderation actions (approve, reject, ban)
└── Stats endpoint

    Reason: Depends on social reports (Phase 7) to have
    content to moderate. Build last.
```

---

## Database Schema Sketch

```sql
-- Users
CREATE TABLE users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email       TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    username    TEXT NOT NULL,
    avatar_url  TEXT,
    role        TEXT NOT NULL DEFAULT 'user',  -- 'user' | 'admin'
    is_banned   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Refresh tokens (server-side revocation)
CREATE TABLE refresh_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT UNIQUE NOT NULL,
    expires_at  TIMESTAMPTZ NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Capsules (core table)
CREATE TABLE capsules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    content         TEXT,
    tags            TEXT[],
    visibility      TEXT NOT NULL DEFAULT 'private',  -- 'private'|'friends'|'public'
    status          TEXT NOT NULL DEFAULT 'locked',   -- 'locked'|'unlocked'|'draft'
    unlock_type     TEXT NOT NULL DEFAULT 'none',     -- 'time'|'location'|'none'
    -- Time unlock
    unlock_at       TIMESTAMPTZ,
    -- Location unlock
    location        GEOGRAPHY(POINT, 4326),           -- creation lat/lon
    unlock_location GEOGRAPHY(POINT, 4326),           -- unlock trigger point (may differ)
    unlock_radius_m INTEGER,                          -- meters
    -- Metadata
    unlocked_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Spatial index (critical for ST_DWithin performance)
CREATE INDEX capsules_location_gist ON capsules USING GIST (location);
CREATE INDEX capsules_unlock_location_gist ON capsules USING GIST (unlock_location);
-- Time unlock index
CREATE INDEX capsules_unlock_at_idx ON capsules (unlock_at)
    WHERE unlock_type = 'time' AND status = 'locked';

-- Media references (up to 9 per capsule)
CREATE TABLE media_refs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    capsule_id  UUID NOT NULL REFERENCES capsules(id) ON DELETE CASCADE,
    object_key  TEXT NOT NULL,   -- path in OSS: capsules/{uuid}/{n}.jpg
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (capsule_id, sort_order),
    CHECK (sort_order BETWEEN 0 AND 8)  -- max 9 images, 0-indexed
);

-- Device tokens (push notifications)
CREATE TABLE device_tokens (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    fcm_token   TEXT UNIQUE NOT NULL,
    platform    TEXT NOT NULL,  -- 'android' | 'ios'
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Social: likes
CREATE TABLE likes (
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    capsule_id  UUID NOT NULL REFERENCES capsules(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, capsule_id)
);

-- Social: comments
CREATE TABLE comments (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    capsule_id  UUID NOT NULL REFERENCES capsules(id) ON DELETE CASCADE,
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Reports
CREATE TABLE reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reporter_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    capsule_id      UUID NOT NULL REFERENCES capsules(id) ON DELETE CASCADE,
    reason          TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',  -- 'pending'|'resolved'|'dismissed'
    resolved_at     TIMESTAMPTZ,
    resolved_by     UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## Critical Architecture Risks

### Risk 1: Gaode SDK React Native Binding Quality (HIGH impact)
The React Native Gaode Map ecosystem has multiple community libraries of varying maintenance levels. `expo-gaode-map` (TomWq, 2025) and `react-native-amap-geolocation` are candidates, but background geofence wake reliability on iOS requires careful testing. **Mitigation:** Spike this in Phase 6 before committing. Have a fallback: if background geofence is unreliable, fall back to foreground-only polling with a user-visible "check nearby capsules" button.

### Risk 2: APScheduler State After Restart
If the FastAPI container restarts mid-minute, in-flight unlock events may be missed for up to 60 seconds. **Mitigation:** Use `SQLAlchemyJobStore` with the PostgreSQL DB as the APScheduler backend. The job survives restarts. The 60-second window is acceptable for a course project.

### Risk 3: Media Cleanup on Capsule Deletion
If a capsule is deleted, `media_refs` rows are cascade-deleted, but the OSS objects are not automatically purged. **Mitigation:** Either implement a DELETE handler that calls `oss_client.delete_object(key)` for each `media_refs` row before committing the capsule deletion, or run a nightly cleanup job comparing `media_refs` to OSS object list.

### Risk 4: Location Spoof Prevention
The hybrid architecture requires trusting the client-reported GPS coordinates. A determined user could POST fabricated coordinates. **Mitigation for course project:** Server logs the submitted coordinates; visual inconsistency is detectable in admin view. Full anti-spoof (certificate pinning + server-side location history analysis) is out of scope for the deadline.

---

## Sources

- PostGIS ST_DWithin geofence pattern: https://dev.to/kamal_deeppareek_f5bb5d8/how-to-implement-geofencing-using-python-and-postgis-4l61
- FastAPI + GeoAlchemy2 integration: https://medium.com/@notarious2/working-with-spatial-data-using-fastapi-and-geoalchemy-797d414d2fe7
- Moving objects geofencing with PostGIS: https://www.crunchydata.com/blog/moving-objects-and-geofencing-with-postgres-postgis
- Presigned URL upload pattern: https://medium.com/@sanmugamsanjai98/secure-file-uploads-made-simple-mastering-s3-presigned-urls-with-react-and-fastapi-258a8f874e97
- APScheduler with FastAPI: https://rajansahu713.medium.com/implementing-background-job-scheduling-in-fastapi-with-apscheduler-6f5fdabf3186
- FCM React Native architecture: https://rnfirebase.io/messaging/usage
- Client-side vs server-side geofence tradeoffs: https://developers.google.com/maps/architecture/navsdk-client-side-geofences
- expo-gaode-map (2025): https://github.com/TomWq/expo-gaode-map
- react-native-amap-geolocation: https://github.com/reactnativecomponent/react-native-amap-geolocation
- FastAPI background tasks documentation: https://fastapi.tiangolo.com/tutorial/background-tasks/
