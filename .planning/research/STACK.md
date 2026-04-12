# Stack Research

**Project:** 时光胶囊·校园 (Campus Time Capsule)
**Researched:** 2026-04-12
**Mode:** Ecosystem

---

## Recommended Stack

### Frontend (React Native)

| Library | Version | Purpose | Rationale |
|---------|---------|---------|-----------|
| expo | ~55.0.x | Project runtime + build tooling | SDK 55 is the current stable release (includes RN 0.83, React 19.2). New Architecture is mandatory and default — no legacy bridge overhead. Bare workflow required for Amap native module linking. |
| react-native | 0.83.x | Core framework | Bundled with Expo SDK 55. New Architecture (JSI + Fabric) is the only supported mode from SDK 55 onward. |
| expo-router | ^4.x (ships with SDK 55 as Router v7) | File-based navigation | Built on React Navigation 7. Recommended for all new Expo projects. File-based routing maps cleanly to the app's screens (map, timeline, capsule detail, auth). Eliminates manual stack/tab navigator wiring. React Navigation directly is only better if you need extreme navigation customization — not the case here. |
| @tanstack/react-query | ^5.x | Server state / API data fetching | Handles caching, background refetch, optimistic updates out of the box. Ideal for capsule feed and map pins which need stale-while-revalidate semantics. Lighter than RTK Query for a solo dev without Redux's boilerplate. |
| zustand | ^5.x | Client-only UI state | Auth tokens, draft capsule state, UI toggles. ~1 KB bundle vs Redux Toolkit's overhead. No context provider wrapping needed. For a solo-dev project this complexity ceiling is sufficient. |
| react-native-amap3d (qiuxiang) | ^3.2.x | Map rendering (Amap 3D SDK) | The only actively maintained React Native wrapper for Amap's 3D SDK supporting both Android and iOS. v3.2.4 released July 2023; project is in maintenance-only mode (no new features). Works with Amap Android SDK v9.x and iOS SDK v9.x. **Risk: does not officially declare New Architecture support.** Mitigated by RN 0.76+ interop layer which handles most old-arch native modules transparently. |
| @uiw/react-native-amap-geolocation | ^3.x | GPS positioning via Amap | Provides Amap-flavored geolocation (returns WGS84 converted to GCJ02, Amap-standard address lookup). Required because browser/RN geolocation returns WGS84 which will be offset on Amap maps inside China. |
| expo-location | ^18.x (SDK 55) | Background geofence polling | Used for background task registration. Combined with expo-task-manager for periodic location checks that trigger capsule unlock. See geofencing note below. |
| expo-image-picker | ^16.x (SDK 55) | Photo selection (up to 9 images) | Official Expo SDK module, zero manual native linking, full managed lifecycle. Supports multiple selection, quality compression, and cropping. For bare workflow, works identically to managed. Preferred over react-native-image-picker for simpler permission handling in SDK 55. |
| expo-image | ^2.x (SDK 55) | Performant image rendering | Blurhash placeholders, progressive loading, memory caching. Replaces the default RN Image for capsule content rendering. |
| expo-secure-store | ^14.x | JWT token storage | Stores access/refresh tokens in iOS Keychain / Android Keystore. Never use AsyncStorage for tokens. |
| expo-notifications | ^0.x (SDK 55) | Local + push notification receipt | Handles notification display in-app. Delegates push receipt to JPush on Android (see infrastructure). On iOS, uses APNs through Expo's push pipeline or directly. |
| react-hook-form | ^7.x | Form validation | Capsule creation form, auth forms. Lighter than Formik, excellent TypeScript support, minimal re-renders. |
| zod | ^3.x | Schema validation (shared) | Validates form inputs client-side and can share schema types with backend via API contract. |
| date-fns | ^3.x | Date formatting/manipulation | Capsule unlock date display, timeline sorting. Tree-shakeable. Do not use moment.js (deprecated, large bundle). |
| react-native-mmkv | ^3.x | Fast local persistence | Persists non-sensitive state (capsule drafts, map viewport, filter prefs). ~30x faster than AsyncStorage. Synchronous reads suit map viewport restore on app resume. |

#### Geofencing Implementation Note

Amap's own geofencing SDK (AMapGeofenceManager on Android, AMapGeofenceRegion on iOS) is the gold standard for geofence accuracy inside China because it uses Amap's corrected GCJ02 coordinates natively. However, wrapping it in React Native for background use is non-trivial.

**Recommended approach for this project:** Use `expo-location` + `expo-task-manager` to register a background location task that fires every ~5 minutes when the user is inside the campus bounding box. On each wake, query the FastAPI backend (`/capsules/nearby?lat=&lon=&radius=`) using PostGIS `ST_DWithin` to check for newly unlockable location-triggered capsules. This avoids a custom native geofencing module while still satisfying the "enter geofence → unlock" requirement. The 5-minute poll interval is acceptable for a campus radius use case.

**Why not Transistorsoft react-native-background-geolocation:** It costs $499/app for commercial use and its geofencing fires via OS APIs (CLRegion/Geofences API) which use WGS84, causing coordinate drift on Amap's GCJ02 maps.

---

### Backend (FastAPI + Python)

| Library | Version | Purpose | Rationale |
|---------|---------|---------|-----------|
| fastapi | ^0.115.x | Web framework | Current stable as of early 2026. Pydantic v1 support fully dropped; Pydantic v2 is required. Auto-generates OpenAPI schema, reducing manual API documentation burden. |
| uvicorn[standard] | ^0.30.x | ASGI server | Standard choice for FastAPI. Use `[standard]` extra for uvloop + httptools for best async throughput. Behind nginx in production. |
| pydantic | ^2.12.x | Request/response validation | Required by FastAPI 0.115+. v2's Rust core is 5-17x faster than v1. |
| pydantic-settings | ^2.x | Config from env vars | Loads `.env` / environment variables into typed settings objects. Replaces manual `os.getenv()` calls. |
| sqlalchemy | ^2.0.49 | ORM | Use async engine (`create_async_engine`) with `postgresql+asyncpg://` URL. SQLAlchemy 2.0 style (not 1.x legacy). Enables non-blocking DB operations under async FastAPI. |
| asyncpg | ^0.30.x | Async PostgreSQL driver | Required by SQLAlchemy async. Significantly faster than psycopg2 in async context (3-5x more req/s). Do not use psycopg2 — it blocks the event loop. |
| alembic | ^1.14.x | Database migrations | Industry standard for SQLAlchemy migrations. Configure with `async` connection for consistency with app. Run migrations synchronously at deploy time (separate step, not at startup). |
| geoalchemy2 | ^0.16.x | PostGIS type support | Provides SQLAlchemy column types for PostGIS geometry columns. Required for storing and querying `GEOGRAPHY(POINT)` columns. |
| pwdlib[bcrypt] | ^0.2.x | Password hashing | Replacement for abandoned `passlib`. FastAPI docs updated to recommend `pwdlib`. Use bcrypt extra. Do NOT use `passlib` — last released 2022, has known bcrypt compatibility issues with newer Python. |
| authlib | ^1.3.x | JWT creation/verification | Replacement for abandoned `python-jose`. Actively maintained, covers OAuth2 + JWT. Do NOT use `python-jose` — last released 3 years ago, security library must be maintained. |
| python-multipart | ^0.0.9 | File upload parsing | Required by FastAPI for `multipart/form-data` image uploads. |
| httpx | ^0.27.x | Async HTTP client | For calling Amap REST API (geocoding, static map tiles) from the backend. Async-native, pairs naturally with FastAPI. |
| redis | ^5.x (redis-py async) | Caching + rate limiting | Cache expensive geospatial queries (nearby capsules per location) and capsule unlock status. Rate-limit capsule creation. Use `redis.asyncio` client. |
| celery | ^5.x with redis broker | Background task queue | Scheduled capsule unlock checks (time-triggered capsules), notification dispatch. Alternatively use APScheduler for simpler setup — Celery is worth it only if push notification volume grows. For 2-month timeline, consider APScheduler first. |
| apscheduler | ^3.10.x | Lightweight scheduler (alt to Celery) | For time-triggered unlock: run a cron job every minute scanning capsules whose `unlock_at <= now()`. Simpler than Celery for solo dev, adequate for 500 concurrent user scale. |
| boto3 | ^1.34.x | OSS/S3 file upload | Alibaba Cloud OSS is S3-compatible. Use boto3 with OSS endpoint (`oss-cn-{region}.aliyuncs.com`) and `virtual-hosted` style. Generate presigned upload URLs so mobile client uploads directly to OSS (avoids routing image data through app server). |

#### Scheduler Choice Guidance

Use **APScheduler** for MVP. Only introduce Celery if you need: reliable task retry on failure, distributed workers, or >1K notification dispatches/minute. A course project serving a single campus does not need Celery's complexity.

---

### Database

| Component | Version | Purpose | Rationale |
|-----------|---------|---------|-----------|
| PostgreSQL | 16.x | Primary database | PostGIS 3.4 ships with PG16. Stable, well-documented, Docker-official image available. |
| PostGIS | 3.4.x | Geospatial extensions | Enables `GEOGRAPHY(POINT, 4326)` columns and `ST_DWithin` for geofence queries. Use `GEOGRAPHY` type (not `GEOMETRY`) for distance queries in meters — it handles Earth's curvature, no manual projection math needed. |
| pgvector | — | Not needed | The app has no embedding/similarity search requirements. Do not add unnecessary extensions. |

#### Key Schema Decisions

**Capsule location column type:** `GEOGRAPHY(POINT, 4326)` not `GEOMETRY`. `ST_DWithin` on GEOGRAPHY uses meters directly:

```sql
SELECT * FROM capsules
WHERE ST_DWithin(location::geography, ST_MakePoint($lon, $lat)::geography, $radius_meters)
AND is_public = true AND unlocked = false;
```

**Spatial index:** `CREATE INDEX ON capsules USING GIST(location)` — mandatory for performance. Without it, `ST_DWithin` does a full table scan.

**ORM:** SQLAlchemy 2.0 async with GeoAlchemy2 for the `location` column. Use `WKTElement` for inserts, `ST_AsGeoJSON` for reads.

---

### Infrastructure

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Object Storage | Alibaba Cloud OSS (cn-hangzhou or cn-shanghai region) | Server is on Alibaba Cloud/Huawei Cloud per project constraints. OSS and COS are price-equivalent; prefer OSS if backend is on Alibaba Cloud to avoid inter-cloud egress fees. Use presigned PUT URLs from backend — mobile client uploads directly, bypassing the app server. Free tier: 5 GB/month standard storage, 1 GB/month outbound traffic. |
| Image upload flow | Client → presigned OSS URL (direct upload) → notify backend with OSS key | Never route image bytes through FastAPI — it saturates the event loop and wastes server bandwidth. Backend generates presigned URL, client PUTs to OSS, client POSTs the OSS object key to backend to finalize capsule record. |
| Push Notifications (Android) | JPush (极光推送) v3.2.x (`jpush-react-native`) | FCM is blocked in mainland China. JPush delivers 10B+ messages/day, supports Huawei/Xiaomi/OPPO/VIVO manufacturer channels (required for background delivery when app is killed). v3.2.1 published April 2026. New Architecture interop layer handles old-arch bridge transparent to RN 0.76+. |
| Push Notifications (iOS) | APNs via Expo Push Service or JPush iOS SDK | In China, APNs works normally (Apple servers are accessible). For simplicity, use JPush's iOS SDK in the same integration so both platforms share one push SDK and one backend call. |
| Push architecture | Backend calls JPush REST API → JPush dispatches to APNs/manufacturer channels | Backend uses `httpx` to POST to `https://api.jpush.cn/v3/push`. Never call APNs directly from backend — manufacturer channel routing is only available via JPush/Getui. |
| Containerization | Docker + docker-compose | Backend + PostgreSQL + Redis in compose. Matches Alibaba Cloud / Huawei Cloud ECS deployment. Use `postgis/postgis:16-3.4` official image, not plain `postgres:16` (PostGIS pre-installed). |
| Reverse proxy | Nginx | TLS termination, static file serving for admin web panel, proxy to uvicorn. Use `nginx:alpine`. |
| Admin backend | FastAPI + Jinja2 templates or a lightweight React SPA | The project requires an admin web panel for moderation. Jinja2 server-rendered HTML is fastest to implement for a solo dev. A separate React SPA adds a second build pipeline. Recommendation: FastAPI + Jinja2 for admin, API-only for mobile. |
| CI | GitHub Actions (basic) | Lint + test on push. Docker build check. Not required for course project but low effort to add. |

---

### What NOT to Use

| Library / Service | Category | Why Not |
|-------------------|----------|---------|
| Google Maps / Mapbox | Maps | Blocked in mainland China without VPN. Coordinates would be in WGS84 causing visible offset on Chinese maps. Use Amap exclusively. |
| Firebase Cloud Messaging (FCM) | Push Notifications | Google services blocked in China. FCM messages to Chinese Android devices silently fail unless device has Google Play Services (rare on mainland Chinese phones). |
| react-native-maps | Map component | Wraps Google Maps and Apple Maps. No Amap support. Useless in China context. |
| python-jose | JWT | Last commit 3 years ago. Security libraries must be maintained. Use `authlib` instead. |
| passlib | Password hashing | Abandoned since 2022. Has bcrypt compatibility issues with Python 3.12+. Use `pwdlib[bcrypt]` or direct `bcrypt` package. |
| psycopg2 | PostgreSQL driver | Synchronous driver blocks FastAPI's event loop under load. Use `asyncpg`. |
| moment.js | Date handling | 300 KB bundle, deprecated. Use `date-fns` (tree-shakeable, ESM-compatible). |
| AsyncStorage | Token storage | Unencrypted plain-text storage. JWT tokens must go in `expo-secure-store` (Keychain/Keystore). |
| Expo Managed Workflow (fully managed) | Build workflow | react-native-amap3d requires native module linking which needs the bare workflow. Start with `npx create-expo-app --template bare-minimum` or eject early. |
| Redux Toolkit | State management | Overkill for a solo-dev project with this complexity. Zustand provides 80% of the value at 20% of the setup cost. Add Redux Toolkit only if team grows. |
| Transistorsoft react-native-background-geolocation | Geofencing | $499 commercial license per app. Overkill when expo-location + server-side PostGIS polling achieves the same functional result for a campus-radius geofence. |
| Celery (for MVP) | Task queue | Higher ops complexity than APScheduler for the unlock notification use case. Introduce only if APScheduler becomes insufficient. |
| video/audio upload | Media | Explicitly out of scope per PROJECT.md. Do not add FFmpeg, react-native-video, or audio recording libraries. |
| Socket.io / WebSockets | Real-time | Real-time chat is explicitly out of scope. Polling is sufficient for capsule unlock status. |

---

## Chinese-Ecosystem-Specific Notes

1. **Coordinate system:** All location data in China must use GCJ02 (Mars Coordinates), not WGS84. Amap SDK returns GCJ02. When storing to PostGIS, store as-is in GCJ02. When doing `ST_DWithin` proximity queries, both stored point and query point must be in the same system (both GCJ02). Do not convert to WGS84 for storage — it complicates the round-trip.

2. **Amap API key requirements:** Amap requires separate keys for Android package name and iOS Bundle ID. Register at [console.amap.com](https://console.amap.com). Free quota: 5,000 location API calls/day and 1M map tile loads/day — adequate for a course project.

3. **PIPL compliance:** Per project security requirements, do not log user location coordinates in plain text. Mask or hash coordinates in application logs. Location data is "sensitive personal information" under China's Personal Information Protection Law.

4. **App Store distribution (iOS):** Distributing on China App Store requires an ICP filing (ICP备案). For a university course project demonstrated internally, this is not required. TestFlight or enterprise certificate distribution is sufficient.

5. **Android distribution:** China has no Google Play. For a course project, distribute via direct APK sideload or internal testing via Expo EAS Build (no Play Store submission needed).

6. **OSS CNAME requirement (2025 change):** Since March 20, 2025, new OSS users in Chinese mainland regions must use a custom domain (CNAME) for data API operations on default public endpoints. Configure a custom domain early or use an internal network endpoint if backend is co-located with OSS in the same Alibaba Cloud VPC.

---

## Confidence Levels

| Area | Confidence | Notes |
|------|------------|-------|
| React Native core (Expo SDK 55, RN 0.83) | HIGH | Verified against official Expo changelog — SDK 55 is current stable as of January 2026 |
| expo-router for navigation | HIGH | Official Expo recommendation for all new projects, built on RN 7 |
| TanStack Query v5 | HIGH | Official docs confirm RN support; v5 is current stable |
| Zustand v5 | HIGH | Current stable, widely adopted for RN solo projects |
| FastAPI + Pydantic v2 + SQLAlchemy 2.0 async | HIGH | Verified via PyPI, official docs, and multiple 2025 production guides |
| asyncpg over psycopg2 | HIGH | Documented 3-5x throughput advantage in async context |
| pwdlib + authlib replacing passlib + python-jose | HIGH | Confirmed via FastAPI GitHub discussion #11773 and official FastAPI doc updates |
| PostGIS ST_DWithin for geofencing | HIGH | Official PostGIS docs; spatial index requirement well-documented |
| GeoAlchemy2 for PostGIS integration | MEDIUM | Actively maintained, but verify version compatibility with SQLAlchemy 2.0.49 at install time |
| react-native-amap3d (qiuxiang) | MEDIUM | Maintenance-only status; New Architecture interop assumed via RN 0.76+ bridge compatibility layer but not officially confirmed by maintainer |
| @uiw/react-native-amap-geolocation | MEDIUM | Active repo but last major version timing unclear; verify npm page before pinning |
| expo-location background geofence polling | MEDIUM | Approach is sound but background task execution on heavily restricted Chinese Android OEMs (Huawei EMUI, Xiaomi MIUI) may require battery optimization whitelisting by the user |
| JPush v3.2.x New Architecture compatibility | MEDIUM | v3.2.1 published April 2026 suggests active maintenance; RN interop layer covers old-arch modules, but should test on RN 0.83 before committing |
| Alibaba Cloud OSS presigned upload | HIGH | S3-compatible API well-documented; presigned URL pattern is standard |
| GCJ02 coordinate system handling | HIGH | Not a library question — factual: all Amap SDK output is GCJ02, must store and query in same system |
| APScheduler for time-triggered unlocks | MEDIUM | Works for low-scale, but verify thread-safety with async FastAPI (use `AsyncIOScheduler`, not `BackgroundScheduler`) |

---

## Installation Reference

```bash
# ---- React Native (Expo bare) ----
npx create-expo-app@latest campus-capsule --template bare-minimum
cd campus-capsule

# Navigation
npx expo install expo-router

# Data fetching & state
npm install @tanstack/react-query zustand

# Amap maps & geolocation
npm install react-native-amap3d @uiw/react-native-amap-geolocation

# Location (background tasks)
npx expo install expo-location expo-task-manager

# Image handling
npx expo install expo-image-picker expo-image

# Auth & storage
npx expo install expo-secure-store expo-notifications

# Forms & validation
npm install react-hook-form zod

# Utilities
npm install date-fns react-native-mmkv

# Push (JPush)
npm install jpush-react-native jcore-react-native


# ---- Python backend ----
pip install fastapi "uvicorn[standard]" \
  "pydantic>=2.12" pydantic-settings \
  "sqlalchemy>=2.0.49" asyncpg \
  alembic geoalchemy2 \
  "pwdlib[bcrypt]" authlib \
  python-multipart httpx \
  redis apscheduler \
  boto3


# ---- Docker (PostGIS image) ----
# Use: postgis/postgis:16-3.4
# NOT: postgres:16 (no PostGIS pre-installed)
```

---

## Sources

- Expo SDK 55 changelog: https://expo.dev/changelog/sdk-55
- React Native 0.83 release: https://reactnative.dev/blog/2025/12/10/react-native-0.83
- Expo Router docs: https://docs.expo.dev/router/introduction/
- TanStack Query v5 RN docs: https://tanstack.com/query/v5/docs/react/react-native
- FastAPI release notes: https://fastapi.tiangolo.com/release-notes/
- FastAPI passlib deprecation discussion: https://github.com/fastapi/fastapi/discussions/11773
- SQLAlchemy async docs: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- PostGIS ST_DWithin: https://postgis.net/docs/ST_DWithin.html
- react-native-amap3d: https://github.com/qiuxiang/react-native-amap3d
- uiw react-native-amap-geolocation: https://github.com/uiwjs/react-native-amap-geolocation
- JPush React Native: https://github.com/jpush/jpush-react-native
- Alibaba Cloud OSS S3 compatibility: https://www.alibabacloud.com/help/en/oss/developer-reference/compatibility-with-amazon-s3
- OSS CNAME requirement (March 2025): https://www.alibabacloud.com/help/en/oss/developer-reference/use-aws-sdks-to-access-oss
- expo-location background geofencing: https://docs.expo.dev/versions/latest/sdk/location/
