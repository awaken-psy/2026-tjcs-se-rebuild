# Project Research Summary

**Project:** 时光胶囊·校园 (Campus Time Capsule)
**Domain:** Campus location-based memory / digital time capsule mobile app
**Researched:** 2026-04-12
**Confidence:** HIGH

## Executive Summary

Campus Time Capsule is a location-aware memory app where students "bury" digital capsules at campus GPS coordinates and unlock them later via time or proximity triggers. The product lives or dies on a single emotional loop -- BURY, WAIT, OPEN -- and every architectural decision must serve that loop's reliability. Experts build this class of app with a hybrid geofence model: the client triggers location checks, but the server owns the spatial computation and unlock truth via PostGIS `ST_DWithin`. This keeps unlock events authoritative, prevents client-side spoofing trivially, and avoids the battery drain of continuous background GPS polling.

The recommended stack is React Native (Expo bare workflow, SDK 55) for mobile, FastAPI with async SQLAlchemy over PostgreSQL/PostGIS for the backend, Alibaba Cloud OSS for media via presigned URLs, and JPush for push notifications in mainland China. Two decisions dominate project risk: (1) the GCJ-02 coordinate system must be used consistently everywhere -- Gaode SDK returns GCJ-02 natively, so use that instead of raw device WGS-84, and store and query everything in GCJ-02; (2) push notification delivery in China is unreliable by default -- JPush with vendor-specific channels (Huawei HMS, Xiaomi MIUI Push, OPPO, Vivo) is required, and push must be treated as best-effort so the core loop degrades gracefully without it. The most dangerous pitfalls are coordinate system mismatch (silently breaks geofencing), using the wrong async DB driver (blocks the event loop under load), and attempting background geofencing in Expo managed workflow (does not work in production).

## Key Findings

### Recommended Stack

The stack is a React Native + FastAPI + PostGIS combination, chosen for China-ecosystem compatibility and solo-developer velocity. Every library was vetted for active maintenance and mainland China suitability.

**Core technologies:**
- **Expo SDK 55 (bare workflow) + React Native 0.83:** Mobile framework -- bare workflow required because Amap native modules need manual linking; managed workflow cannot support geofencing
- **react-native-amap3d (qiuxiang) v3.2.x:** Map rendering -- only actively maintained Amap wrapper; maintenance-only status but RN 0.76+ interop layer covers it
- **@uiw/react-native-amap-geolocation v3.x:** GPS positioning via Amap -- returns GCJ-02 natively, avoiding WGS-84 offset issues
- **FastAPI 0.115.x + Pydantic v2 + SQLAlchemy 2.0 async:** Backend framework -- async throughout with `postgresql+asyncpg://` driver (not psycopg2)
- **PostgreSQL 16 + PostGIS 3.4:** Database with spatial extensions -- `GEOGRAPHY(POINT, 4326)` columns and `ST_DWithin` for geofence queries
- **pwdlib[bcrypt] + authlib:** Auth -- replaces abandoned passlib and python-jose; confirmed by FastAPI official docs
- **APScheduler 3.10.x (AsyncIOScheduler):** Time-triggered unlock scheduler -- simpler than Celery for a single-campus scale; Celery only if push volume exceeds ~1K/min
- **Alibaba Cloud OSS + boto3:** Object storage via presigned PUT URLs -- client uploads directly, FastAPI never holds image bytes
- **JPush v3.2.x:** Push notifications -- FCM is blocked in China; JPush routes through Huawei/Xiaomi/OPPO/Vivo vendor channels

**Critical version requirements:**
- Use `postgresql+asyncpg://` connection string (not `postgresql://`) -- wrong driver silently blocks event loop
- Use `postgis/postgis:16-3.4` Docker image (not plain `postgres:16`)
- Expo bare workflow from project start (not managed; cannot add Amap native modules later without eject)
- APScheduler must use `AsyncIOScheduler` (not `BackgroundScheduler`) to stay on the async event loop

### Expected Features

**Must have (table stakes):**
- GPS-pinned capsule creation with Amap map preview -- core product identity
- Time-based unlock with push notification -- implied by "time capsule" naming
- Location-based unlock (geofence) via server-side ST_DWithin -- differentiates from diary apps
- Text + up to 9 images per capsule -- minimum viable emotional content
- "My capsules" list with unlock status -- without it, users forget and abandon
- Campus map view of public capsules with locked/unlocked markers -- spatial discovery surface
- Public / private / friends visibility -- privacy control is table stakes for Chinese social apps
- Unlock notification (push) -- users must know when a capsule opens
- Account system with JWT (access + refresh tokens in SecureStore) -- required for persistence
- Like / comment on unlocked public capsules -- minimum social layer
- Report + admin moderation -- required for campus content compliance

**Should have (differentiators):**
- Cross-generational discovery: public location-unlock capsules visible to any user who visits the GPS point after unlock -- the product's signature experience
- Campus landmark tagging: pre-seeded POI names ("library plaza") instead of raw coordinates -- emotional resonance
- Graduation capsule mode: special template for graduation-week capsules sealed 1/3/5 years -- peak motivation moment
- "Years Later" notification framing: "You buried this 847 days ago" display -- low-cost high-impact emotional punch
- Campus memory heatmap: aggregated density visualization on map -- meta-narrative about campus life

**Defer (v2+):**
- Capsule chain (response slots + re-seal) -- complex data model, moderation overhead
- Campus landmark tagging and heatmap -- require capsule density and data to be meaningful
- Location-unlock (geofence) can be deferred past initial MVP if time-pressured; time-unlock proves the core loop first

### Architecture Approach

A single FastAPI process serves both the mobile API and the admin web panel. The mobile app uses a hybrid geofence model: client polls foreground location (or receives Gaode SDK background geofence wake), sends coordinates to the server, and the server runs `ST_DWithin` in PostGIS to authoritatively validate and record the unlock. Media flows through presigned URLs directly to/from Alibaba Cloud OSS, never through FastAPI. APScheduler runs in-process to poll for time-expired capsules every 60 seconds. Push notifications dispatch via JPush REST API, not FCM.

**Major components:**
1. **React Native mobile app (Expo bare)** -- map rendering, foreground location polling, background geofence wake, push receipt, all UI
2. **FastAPI backend (single process)** -- business logic, auth, unlock validation, presigned URL generation, APScheduler, push dispatch via JPush REST API
3. **PostgreSQL + PostGIS** -- all persistent data, spatial queries, authoritative geofence computation
4. **Alibaba Cloud OSS (MinIO for local dev)** -- binary media storage, presigned PUT/GET URLs
5. **JPush** -- push notification dispatch to Android vendor channels + iOS APNs
6. **Admin web SPA (Vite + React)** -- moderation queue, user management, stats; shares FastAPI backend via `/admin/*` routes

### Critical Pitfalls

1. **GCJ-02 vs WGS-84 coordinate mismatch** -- Store and query everything in GCJ-02; use Gaode SDK's location API (returns GCJ-02 natively) instead of expo-location (returns WGS-84). A mismatch silently shifts all geofence results by 50-500 meters.
2. **FCM blocked in China / OEM push kill** -- Use JPush with vendor channels (Huawei HMS, Xiaomi, OPPO, Vivo). Test on a physical Xiaomi or Huawei device from day one. Treat push as best-effort; core loop must work without push (app polls on open).
3. **Expo managed workflow cannot do background geofencing** -- Must use bare workflow (`expo prebuild`). Background geofence requires native OS services not available in Expo Go. The server-side ST_DWithin approach is the reliable fallback if background geofence proves unreliable on Chinese OEMs.
4. **Async SQLAlchemy wrong driver** -- Use `postgresql+asyncpg://` not `postgresql://`. Wrong driver silently blocks the event loop under concurrent load. Add `asyncpg` explicitly to dependencies.
5. **Location spoofing** -- Client-reported GPS is trust-based. For a course project, server logs coordinates and admin can detect anomalies. Full anti-spoof is out of scope.

## Implications for Roadmap

Based on combined research, the following phase structure reflects dependency ordering and risk mitigation.

### Phase 1: Foundation
**Rationale:** Every subsequent feature depends on a running backend with database, migrations, and Docker. Must get the async driver and Alembic configuration right from day one -- these are irreversible mistakes if wrong.
**Delivers:** FastAPI scaffold, PostgreSQL+PostGIS in Docker, Alembic async migrations, initial schema (users, capsules, media_refs, device_tokens), nginx reverse proxy
**Addresses:** Backend infrastructure from FEATURES.md
**Avoids:** Wrong async driver (pitfall 4), missing spatial index (pitfall 5), Alembic not configured for async (pitfall 10)

### Phase 2: Auth
**Rationale:** Every endpoint after this requires authentication. Build it once, correctly, and never revisit. Refresh token rotation and SecureStore must be in place before any user data flows.
**Delivers:** Registration, login, refresh token flow, role middleware (user/admin), JWT in SecureStore on mobile
**Addresses:** Account system from FEATURES.md table stakes
**Avoids:** Insecure token storage (pitfall 7), no refresh rotation

### Phase 3: Capsule Core (CRUD, no unlock logic yet)
**Rationale:** Capsule is the central data entity. Build the state machine (locked/unlocked/draft) and spatial queries before adding unlock triggers. This lets the map view and list view render data while unlock logic is still being built.
**Delivers:** POST/GET/PUT capsules, GET /capsules/nearby (PostGIS ST_DWithin), capsule detail, visibility controls, GCJ-02 coordinate handling verified
**Addresses:** GPS-pinned creation, campus map view, "my capsules" list from FEATURES.md
**Avoids:** Coordinate system mismatch (pitfall 1) -- validate GCJ-02 round-trip here before building geofence on top

### Phase 4: Media Storage
**Rationale:** Image upload is needed before the UI can show real capsule content. Isolating this from Phase 3 keeps the capsule model unblocked. Client-side compression + presigned URL pattern must be proven early.
**Delivers:** POST /media/presign, POST /media/confirm, presigned GET URLs, client-side compression (expo-image-manipulator, max 1920px, quality 0.7), 5MB per-image server-side limit
**Addresses:** Text + multi-image content from FEATURES.md
**Avoids:** Image upload exhaustion (pitfall 6), FastAPI proxying image bytes

### Phase 5: Unlock Logic + Push
**Rationale:** This is the core product value. Both unlock types (time and location) share the same "update status + fire push" code path -- build them together. APScheduler for time-unlock is straightforward; location-unlock via ST_DWithin checkin is the novel feature.
**Delivers:** APScheduler job for time-unlock, POST /capsules/{id}/checkin for location-unlock, JPush integration, push notification on unlock, device token registration
**Addresses:** Time-based unlock, location-based unlock, unlock notification from FEATURES.md
**Avoids:** Push dead-on-arrival in China (pitfall 2) -- JPush with vendor channels; background geofence complexity (pitfall 3) -- foreground checkin as primary path

### Phase 6: Gaode Maps + Geofence (Mobile)
**Rationale:** Map integration depends on stable backend unlock endpoints. This phase is primarily client-side work. Background geofence via Gaode SDK is a spike -- validate reliability on a physical Chinese Android device, with foreground-only "check nearby" button as fallback.
**Delivers:** Map screen with capsule markers, capsule creation with GPS pin drop, background geofence wake (if reliable), checkin call on geofence entry, campus landmark POI overlay
**Addresses:** Campus map view, location unlock trigger from FEATURES.md
**Avoids:** Background geofence in managed workflow (pitfall 3) -- bare workflow + server-side validation

### Phase 7: Social Features
**Rationale:** Not on the critical path. Add after unlock loop is proven end-to-end. Keep social interactions asynchronous (comments, not chat) to preserve product identity.
**Delivers:** Like, comment, report endpoints; in-app badge counts (not push) for social interactions; report queue feeds admin
**Addresses:** Like/comment, report/moderation from FEATURES.md

### Phase 8: Admin Dashboard + Polish
**Rationale:** Admin depends on having content to moderate (from Phase 7 social features). Build last. For a course project, a minimal admin panel is sufficient -- do not over-invest.
**Delivers:** Admin web SPA (Vite+React), moderation queue, user ban/unban, basic stats, unlock animation, "Years Later" framing, graduation capsule template
**Addresses:** Admin backend from FEATURES.md, differentiators D3 and D5
**Avoids:** Admin panel scope creep (solo dev warning)

### Phase Ordering Rationale

- Phases 1-4 build the data layer: database, auth, core entity, media. These have well-documented patterns and low research risk.
- Phase 5 is the highest-risk phase: it combines two novel features (time-unlock scheduling and location-unlock geofencing) with push notification integration in a China-specific ecosystem. This phase must be timeboxed and have a clear fallback (foreground-only checkin if background geofence fails).
- Phase 6 is a client-side spike that validates Phase 5's server-side unlock endpoints in the real mobile context.
- Phases 7-8 are additive and can be cut or simplified if schedule slips, without breaking the core loop.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 5 (Unlock Logic + Push):** JPush vendor channel integration specifics, APScheduler AsyncIOScheduler thread-safety with FastAPI, Gaode SDK background geofence reliability on Chinese OEM Android devices
- **Phase 6 (Gaode Maps + Geofence):** react-native-amap3d New Architecture compatibility with RN 0.83, expo-location background task behavior on EMUI/MIUI, GCJ-02 round-trip validation on physical device

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** FastAPI + SQLAlchemy async + Alembic + Docker Compose is well-documented
- **Phase 2 (Auth):** JWT + refresh token pattern is standard; pwdlib + authlib have current docs
- **Phase 3 (Capsule Core):** CRUD + PostGIS ST_DWithin spatial queries are well-documented
- **Phase 4 (Media Storage):** Presigned URL upload pattern is standard S3/OSS usage

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Verified against official docs, PyPI, Expo changelog. pwdlib/authlib confirmed via FastAPI GitHub discussions. |
| Features | HIGH | Table stakes derived from competitor analysis and App Store research. Differentiators validated against product identity. |
| Architecture | HIGH | Core patterns (hybrid geofence, presigned URLs, APScheduler) are production-proven. GCJ-02 handling is a factual requirement, not a design choice. |
| Pitfalls | HIGH | Coordinate mismatch, FCM-in-China, async driver, Expo managed workflow limitations are all well-documented with multiple source verification. |

**Overall confidence:** HIGH

### Gaps to Address

- **react-native-amap3d New Architecture compatibility:** The library is in maintenance-only mode and does not officially declare RN New Architecture support. The RN 0.76+ interop layer should handle it, but this must be validated by creating a minimal Expo bare project with the Amap module during Phase 6. If it fails, the fallback is `expo-gaode-map` (TomWq, 2025) or writing a thin native module wrapper.
- **Background geofence on Chinese OEM Android devices:** EMUI, MIUI, and ColorOS aggressively kill background tasks. The foreground checkin approach (user opens map, app sends location to server) is the reliable path. Background geofence via Gaode SDK's `AMapGeoFenceManager` must be tested on a physical Xiaomi or Huawei device early in Phase 6. If unreliable, ship foreground-only with a "check nearby capsules" button.
- **APScheduler + async FastAPI thread-safety:** `AsyncIOScheduler` is the correct choice for async FastAPI, but the exact integration pattern (startup/shutdown in lifespan handler, job store persistence across restarts) needs a short spike in Phase 1 or Phase 5.
- **Alibaba Cloud OSS CNAME requirement (March 2025):** New OSS users in Chinese mainland regions must use a custom domain for data API operations. This affects presigned URL generation. Verify during Phase 4 whether the development environment (MinIO) and production (OSS) both work with the same boto3 configuration, or if CNAME setup is needed.
- **JPush New Architecture compatibility on RN 0.83:** JPush v3.2.1 was published April 2026 suggesting active maintenance, but RN interop with old-arch native modules should be tested before committing to JPush. If JPush causes issues, Umeng push (友盟推送) is the alternative with built-in vendor channel routing.

## Sources

### Primary (HIGH confidence)
- Expo SDK 55 changelog and official docs -- framework versions, bare workflow requirements
- FastAPI official docs + GitHub discussions -- pwdlib/authlib migration from passlib/python-jose
- SQLAlchemy 2.0 async documentation -- async engine, async session patterns
- PostGIS official docs -- ST_DWithin, GEOGRAPHY type, GiST spatial indexing
- Alibaba Cloud OSS S3 compatibility documentation -- presigned URL pattern, CNAME requirement
- JPush React Native SDK repository -- vendor channel integration, version compatibility

### Secondary (MEDIUM confidence)
- react-native-amap3d (qiuxiang) GitHub -- maintenance status, New Architecture compatibility inferred from RN interop
- @uiw/react-native-amap-geolocation -- GCJ-02 coordinate output, geolocation accuracy
- expo-location background geofencing docs -- background task limitations, Expo Go vs bare workflow
- Community blog posts on FastAPI + GeoAlchemy2 integration, APScheduler with async FastAPI
- Push notification deliverability research for Chinese Android devices (Braze, Pushy docs)

### Tertiary (LOW confidence)
- GCJ-02 coordinate offset behavior -- factual requirement verified by multiple sources but exact offset magnitude varies by location
- Campus nostalgia emotional design patterns -- academic research, not directly verifiable in code
- PIPL compliance specifics for location data -- contextual knowledge; formal legal review not conducted

---
*Research completed: 2026-04-12*
*Ready for roadmap: yes*
