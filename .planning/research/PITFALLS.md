# Pitfalls Research: 时光胶囊·校园 (Campus Time Capsule)

**Domain:** Location-based mobile app with time/geo triggers
**Stack:** React Native + FastAPI + PostgreSQL/PostGIS + Gaode Maps
**Researched:** 2026-04-12
**Overall confidence:** HIGH (stack-specific sources verified, China ecosystem from community reports)

---

## Critical Pitfalls (will break the project)

### 1. Coordinate System Mismatch: WGS-84 vs GCJ-02

**What goes wrong:** China mandates all map services (including Gaode/AMap) use GCJ-02 ("Mars coordinates"), not the WGS-84 standard that the device GPS hardware outputs. If you store raw GPS coordinates from `expo-location` or the device and feed them directly to geofence distance calculations, every point will appear shifted by 50–500 meters — enough to make campus-area geofences fire incorrectly or never fire at all.

**Why it happens:** The offset is not a fixed delta; it is a complex non-linear function that varies with position. You cannot eyeball it. The GCJ-02 encoding algorithm is documented in libraries like [eviltransform](https://github.com/googollee/eviltransform), but developers often forget the conversion step because coordinates look plausibly correct on first glance.

**Consequences:** Geofence unlock triggers either fire prematurely (capsules unlock when the user is outside the campus), fail to fire at all, or fire at random, destroying the core "arrive at location, unlock" experience. PostGIS distance queries comparing stored GCJ-02 map pin coordinates against unconverted WGS-84 device positions will produce silently wrong results.

**Warning signs:**
- Map pins appear to be in the right area visually but capsules never unlock on approach
- Geofence radius checks pass when the user is clearly elsewhere
- Haversine/PostGIS distance calculations return values that are off by 50–600 m on test walks

**Prevention:**
- Decide on one canonical coordinate system for the database — use GCJ-02 throughout since Gaode is the map layer
- When reading device GPS (WGS-84), convert to GCJ-02 immediately at the point of capture before storing or comparing
- Use Gaode SDK's built-in location API (`AMapLocation`) which already returns GCJ-02, bypassing the conversion entirely — prefer this over `expo-location` for all location reads on the map screen
- For PostGIS queries triggered server-side, ensure all stored coordinates and all incoming coordinates use the same system; add a comment in the schema

**Relevant phase:** Geolocation/map foundation phase (must be solved before any geofence feature is built)

---

### 2. Push Notifications Are Dead-on-Arrival Without Manufacturer Channel Integration

**What goes wrong:** FCM (Firebase Cloud Messaging) is blocked in mainland China. Using Expo's default push notification infrastructure (which routes through FCM on Android) means zero push delivery to Chinese Android devices. Additionally, even domestic push services (JPush, Umeng) deliver zero notifications when the app is force-killed on Huawei, Xiaomi, OPPO, or Vivo devices unless the app is registered with the manufacturer's proprietary push channel (HMS, MIUI Push, OPPO Push, Vivo Push).

**Why it happens:** Chinese OEM Android variants replace the standard Android notification pipeline with their own background management. Aggressive battery optimization kills any service not registered through the OEM's whitelist. The JPush React Native wrapper does not automatically request `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`, and its auto-linking has known silent initialization failure modes requiring manual native integration.

**Consequences:** The "time-triggered capsule unlock" notification — arguably the emotional core of the product — never arrives. Users open the app days later, find unlocked capsules with no fanfare, and the whole "moment of rediscovery" experience is lost.

**Warning signs:**
- Notifications arrive on your personal test device (likely whitelisted or Pixel-style device) but not on a Xiaomi or OPPO tester's device
- JPush registration ID logs return null or never completes handshake
- App appears in manufacturer's battery-saver "restricted" list

**Prevention:**
- Use Umeng push (友盟推送) — it has built-in vendor channel routing for Huawei HMS, MIUI, OPPO, Vivo, and Meizu in one SDK, avoiding per-manufacturer integration
- Alternatively JPush also supports vendor channel routing but requires more manual configuration
- Test on a physical Xiaomi or Huawei device from day one, not just an emulator or Pixel
- For the course project scope: consider making push notifications a fallback rather than the primary unlock trigger — the app can poll for unlock status on open, so the experience degrades gracefully without push

**Relevant phase:** Notification and trigger system phase

---

### 3. Expo Managed Workflow Cannot Support Background Geofencing

**What goes wrong:** The geofence unlock mechanism (user walks near a capsule location → app detects entry → capsule unlocks) requires background location monitoring. Expo's managed workflow does not support background geolocation services in Expo Go — they only work in a development build or production build. More critically, `expo-location`'s `startGeofencingAsync` has a [known open issue](https://github.com/expo/expo/issues/25875) on Android where regions fire duplicate events on app start and geofencing tasks are called multiple times.

**Why it happens:** Background geolocation requires native OS-level services (Android `JobScheduler`/`WorkManager`, iOS `CLLocationManager` region monitoring). These cannot be safely sandboxed in Expo Go. The managed workflow's config plugin system can extend native capabilities, but background location requires explicit `Always` permission which App Store review scrutinizes heavily.

**Consequences:** If you build the entire app in managed workflow and test in Expo Go, geofencing appears to work — then fails in production. Or geofence events fire multiple duplicate unlocks, creating confusing UX.

**Warning signs:**
- Geofence task fires twice on app start in testing
- Background unlock works in foreground but not when app is minimized
- `expo-location` background task silently stops after 30 seconds

**Prevention:**
- Use Expo's bare workflow (or `expo prebuild`) from the start of the geofencing phase — do not attempt geofencing in the managed/Expo Go environment
- Consider implementing geofence unlock server-side instead: user foregrounds the app, client sends current location to API, API runs `ST_DWithin` check in PostGIS and returns unlock status — this is reliable, testable, and battery-efficient for a campus-scale app
- The server-side approach eliminates background location permission entirely, which also removes the iOS `Always` permission review risk

**Relevant phase:** Geolocation/geofence phase (architecture decision must be made before implementation begins)

---

### 4. Async SQLAlchemy Wrong Driver = Silent Event Loop Blocking

**What goes wrong:** Using `postgresql://` as the database URL instead of `postgresql+asyncpg://` in an async FastAPI app does not cause an immediate error, but under any concurrent load it blocks the entire event loop, negating all async concurrency. Every request waits for the previous one to finish database I/O.

**Why it happens:** SQLAlchemy silently falls back to synchronous psycopg2 behavior when the driver is not `asyncpg`. The error surfaces only under load testing, not during single-request development.

**Consequences:** Meets the SRS requirement of `>=500 concurrent users` in theory but fails it in practice. The backend appears responsive during solo development, then becomes unacceptably slow under any demo or evaluation scenario.

**Warning signs:**
- Connection string starts with `postgresql://` rather than `postgresql+asyncpg://`
- `asyncpg` not listed in `requirements.txt`
- API responds fine to single requests, hangs on concurrent ab/locust tests

**Prevention:**
- In `database.py`, use `create_async_engine("postgresql+asyncpg://...")` from day one
- Set `expire_on_commit=False` on `AsyncSession` to prevent synchronous attribute refresh after commits
- Use `selectinload()` or `joinedload()` for all relationships — never rely on lazy loading in async context (it will raise `MissingGreenlet` errors)
- Add `asyncpg` to dependencies explicitly, do not assume it is transitively installed

**Relevant phase:** Backend foundation / database setup phase

---

## Major Pitfalls (will hurt quality significantly)

### 5. PostGIS Spatial Index Omission

**What goes wrong:** Running `ST_DWithin(location, user_point, radius)` queries without a GiST spatial index on the geometry column forces a full table scan on every location lookup. For a campus app this will be tolerable at 50 capsules but visibly slow at 500+ and unacceptably slow at demo time.

**Warning signs:**
- `EXPLAIN ANALYZE` shows `Seq Scan` on capsules table for geospatial queries
- Location-based endpoint takes >500ms on any dataset

**Prevention:**
- `CREATE INDEX capsules_location_gidx ON capsules USING GIST (location);` must be in the initial Alembic migration, not added later
- Always use `ST_DWithin` (uses index) not `ST_Distance(...) <` (may not use index depending on planner)
- Run `VACUUM ANALYZE capsules;` after bulk test data inserts

**Relevant phase:** Database schema / initial migration phase

---

### 6. Image Upload Without Compression Will Exhaust Storage and Slow the App

**What goes wrong:** Mobile cameras produce 3–8 MB JPEGs. With 9 images per capsule, a single capsule creation request can send 27–72 MB. This causes upload timeouts on mobile networks, hits server memory limits if you buffer the whole payload in FastAPI, and accumulates storage costs rapidly.

**Warning signs:**
- Upload endpoint times out on 4G during testing
- Server RAM spikes on concurrent upload requests
- Storage bucket fills faster than expected during testing

**Prevention:**
- Compress images client-side before upload using `expo-image-manipulator` — resize to max 1920px and reduce quality to 0.7 before sending
- Use Alibaba Cloud OSS (阿里云 OSS) for object storage, not the local filesystem — do not serve static files through FastAPI in production; generate presigned URLs instead
- For the course project, set a hard server-side limit of 5 MB per image with a 422 response if exceeded, as a safety net
- Stream uploads with multipart form data rather than base64 encoding in JSON (base64 inflates size by ~33%)

**Relevant phase:** Capsule creation phase

---

### 7. JWT Implementation: Missing Refresh Token Rotation and Insecure Storage

**What goes wrong:** Two common mistakes combine: (a) storing JWTs in `AsyncStorage` (React Native's default) which is unencrypted and readable by any code on a rooted device, and (b) issuing long-lived access tokens without rotation, meaning a stolen token grants access until expiry.

**Warning signs:**
- Token stored with `AsyncStorage.setItem('token', ...)` instead of using Keychain/SecureStore
- Access token expiry set to 7 days or more
- No refresh token endpoint exists, only login

**Prevention:**
- Use `expo-secure-store` (wraps iOS Keychain / Android Keystore) for all token storage
- Access token lifespan: 15–60 minutes; refresh token lifespan: 30–90 days with rotation on each use
- Implement refresh token rotation: each use of a refresh token issues a new refresh token and invalidates the old one; store valid refresh tokens in the database
- On logout, delete the refresh token from the database (not just the client)

**Relevant phase:** Authentication phase

---

### 8. React Native FlatList Memory Leaks on Map + List Views

**What goes wrong:** The timeline view (list of all user capsules) and nearby capsules map view both involve potentially long lists with images. Without `removeClippedSubviews`, `getItemLayout`, and proper `keyExtractor`, React Native will mount every list item and keep images in memory, causing the app to slow down and eventually crash on lower-end Android devices — the typical device in a Chinese university student population.

**Warning signs:**
- App slows noticeably after scrolling through 30+ capsules
- Memory footprint grows continuously while browsing list
- iOS performs fine, Android becomes unresponsive

**Prevention:**
- Set `removeClippedSubviews={true}` and `maxToRenderPerBatch={10}` on all FlatLists
- Define `getItemLayout` for any list with fixed-height items (avoids measurement overhead)
- Use `react-native-fast-image` instead of the built-in `Image` component for capsule thumbnails — it caches and manages memory properly
- Wrap `renderItem` in `useCallback` to prevent recreation on every render

**Relevant phase:** UI development phase for list/map screens

---

### 9. FastAPI BackgroundTasks Is Not a Job Queue

**What goes wrong:** FastAPI's built-in `BackgroundTasks` runs in the same process and shares the request thread pool. If you use it for image resizing or thumbnail generation, a burst of uploads will block request handling. It also has no retry mechanism — if the background task fails, it fails silently with no record.

**Warning signs:**
- Upload endpoint becomes slow when multiple uploads happen simultaneously
- Failed image processing leaves orphaned records with no thumbnail

**Prevention:**
- For the course project scope, move image resizing to client-side (see pitfall 6) to eliminate server-side processing entirely
- If server-side processing is needed, use a simple Redis + Celery setup, but only if you have time — this adds operational complexity
- Do not use `BackgroundTasks` for anything that must reliably complete

**Relevant phase:** Image upload implementation phase

---

### 10. Alembic Migration Not Configured for Async from Day One

**What goes wrong:** Alembic's default `env.py` uses synchronous database connections. In an async FastAPI project, this creates a mismatch: migrations run fine, but `autogenerate` may miss schema changes, and running migrations in CI/startup scripts can break if the event loop setup is wrong.

**Warning signs:**
- `alembic revision --autogenerate` generates empty migrations even after schema changes
- `alembic upgrade head` fails with event loop errors in Docker startup

**Prevention:**
- Configure `alembic/env.py` with async patterns from project initialization (use `asyncio.run(run_async_migrations())` pattern documented in SQLAlchemy async migration docs)
- Run `alembic upgrade head` in `docker-compose` startup, not in the FastAPI lifespan — it must complete before the app accepts traffic

**Relevant phase:** Backend foundation phase

---

## Minor Pitfalls (worth knowing)

**React Navigation screen unmount:** Navigation stacks in React Native keep screens mounted by default. Screens with map components that continue polling location will drain battery even when the user navigates away. Use `useFocusEffect` to start/stop location services, not `useEffect`.

**Gaode SDK API key domain restriction:** Gaode's free-tier API keys can be restricted by bundle ID. If the Android package name or iOS bundle ID in your Expo config does not match what you registered in the Gaode console, map tiles will silently fail to load (no error, just blank tiles).

**PostGIS SRID mismatch:** Storing coordinates as `GEOMETRY(Point, 4326)` and querying with `ST_DWithin` using meters requires `ST_DWithin(geography(location), geography(point), meters)` — the default geometry version uses degrees, not meters. A 100-meter radius expressed in degrees (~0.0009) looks correct in code but is actually ~90 meters at mid-latitudes. For a campus app where 50 m precision matters, always cast to `geography` for distance queries.

**Expo SDK upgrade mid-project:** Expo major version upgrades (e.g., SDK 52 to 53) break native dependencies and require rebuilding development clients. Do not upgrade Expo SDK after geofencing, camera, or secure-store features are working — freeze the version and only upgrade deliberately.

**Admin backend scope:** A full React admin dashboard is a second application. For the course deliverable, a simple FastAPI `/admin` route with basic HTML (or a minimal React page) is sufficient. Avoid building a polished admin UI until all core mobile features are proven working.

**PIPL compliance for location data:** China's PIPL (个人信息保护法) requires explicit user consent before collecting location data, with a clear privacy policy stating what is collected and why. An iOS submission without a purpose string in `Info.plist` for `NSLocationWhenInUseUsageDescription` will be rejected by Apple. On Android, you need a privacy policy URL in the Play Store listing. For a course project this is easy to satisfy — just make sure it is done before any demo or submission.

---

## Solo Dev Specific Warnings

### Do Not Build the Admin Panel First

Admin features (user list, capsule moderation, ban controls, statistics dashboard) are visible in the requirements list and feel like "quick CRUD" — they are not. They are a full second surface of the application. The SRS includes them prominently, which creates pressure to implement them early. Defer all admin work until every user-facing feature is end-to-end working. A course evaluator will be a user first.

### The "9 Images per Capsule" Feature Has Hidden Complexity

Supporting up to 9 images per capsule sounds simple but involves: multi-select in the image picker, progress indicators per image, error recovery for partial uploads, a reorder/delete UI, server-side validation of count limits, and correct display in the read view. This is 3–5 days of work, not half a day. Consider reducing to 3 images as the MVP and treating 9 as a stretch goal.

### Test on a Real Android Device, Not Just an Emulator

Geofencing, background location, push notifications, and camera access all behave differently on physical Chinese Android devices versus emulators. If you only test on Xcode Simulator and Android Studio Emulator, you will discover broken geofencing and zero push notifications the week of submission. Buy a Xiaomi or borrow one from a classmate — test every location feature on it weekly.

### Feature Completeness Is an Illusion — Prioritize the Core Loop

The core value stated in PROJECT.md is: "create capsule → wait → unlock → view content — this loop must be smooth and reliable." Every other feature (likes, comments, heatmap, timeline visualization, social sharing) is decoration. If the core loop is buggy, a polished admin page does not save the grade. With a 2-month timeline and solo development, the risk of shipping a feature-complete but core-broken app is real. Cut social features before cutting depth of the core loop.

### Integration Testing Is Not Optional for Geofence + Notification

The most complex path in this app is: user walks to location → client detects entry → server validates → push notification sent → user taps notification → capsule opens. This is a 5-step cross-system flow. Each step can fail independently. Write a simple end-to-end integration test (or a manual test checklist) for this path early — do not leave it until the final week to discover that step 3 never calls step 4.

### Database Schema Changes Mid-Project Without Migrations Will Destroy You

A common shortcut is `Base.metadata.create_all()` during early development instead of Alembic migrations. This works until you need to add a column to a live database — then you either drop and recreate (losing all test data) or write raw SQL alterations. Set up Alembic in phase 1, even if the schema is still evolving. The cost is 30 minutes upfront versus hours of pain mid-project.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Backend foundation | Wrong async driver, no Alembic | Use `postgresql+asyncpg://`, configure Alembic async in phase 1 |
| Auth implementation | Insecure token storage, no rotation | Use `expo-secure-store`, implement refresh token rotation |
| Map/location screen | GCJ-02 coordinate mismatch | Use Gaode SDK location API directly, never raw WGS-84 for storage |
| Geofence unlock | Background location, Expo workflow limits | Decide server-side vs client-side geofence before writing any code |
| Image upload | File size, no compression, local storage | Client-side compress, upload to OSS, presigned URL pattern |
| Push notifications | FCM blocked in China, OEM kill | Integrate Umeng or JPush vendor channels; test on Xiaomi/Huawei |
| Timeline/map list views | FlatList memory leaks | `removeClippedSubviews`, `react-native-fast-image`, `useCallback` |
| Admin features | Scope creep, second full app | Defer until mobile core loop is complete and proven |
| App store submission | Missing iOS permission strings, PIPL | Add `NSLocationWhenInUseUsageDescription`, privacy policy URL |

---

## Sources

- [Expo Location documentation](https://docs.expo.dev/versions/latest/sdk/location/) — background geofencing requirements
- [expo/expo Issue #25875 — Android Geofencing duplicate events](https://github.com/expo/expo/issues/25875)
- [transistorsoft/react-native-background-geolocation](https://github.com/transistorsoft/react-native-background-geolocation) — production geofence patterns
- [React Native geolocation in China (Medium)](https://medium.com/china-software-development/react-native-geolocation-in-china-845318180ea1) — WGS-84 vs GCJ-02
- [GCJ-02 Explained for Developers (HackerNoon)](https://hackernoon.com/why-mapbox-was-the-best-tech-partner-for-my-chinese-coordinate-system-development-azo737mo)
- [eviltransform coordinate conversion library](https://github.com/googollee/eviltransform)
- [jpush/jpush-react-native — Issue #613: No notification when killed in China](https://github.com/jpush/jpush-react-native/issues/613)
- [Push deliverability for Chinese Android devices (Braze)](https://www.braze.com/docs/user_guide/message_building_by_channel/push/best_practices/chinese_push_deliverability)
- [Why Chinese devices fail to receive background notifications (Pushy)](https://support.pushy.me/hc/en-us/articles/360043864791-Why-do-some-Chinese-devices-fail-to-receive-notifications-in-the-background)
- [FastAPI Mistakes That Kill Performance (DEV)](https://dev.to/igorbenav/fastapi-mistakes-that-kill-your-performance-2b8k)
- [Async SQLAlchemy Engine in FastAPI (Medium)](https://mjmichael.medium.com/async-sqlalchemy-engine-in-fastapi-the-guide-e5acdba75c99)
- [Building Production-Grade Async Backend with FastAPI (DEV)](https://dev.to/rosewabere/building-a-production-grade-async-backend-with-fastapi-sqlalchemy-postgresql-and-alembic-2ca4)
- [PostGIS Spatial Indexing Introduction](https://postgis.net/workshops/postgis-intro/indexing.html)
- [PostGIS Performance: Indexing and EXPLAIN (Crunchy Data)](https://www.crunchydata.com/blog/postgis-performance-indexing-and-explain)
- [JWT Best Practices for Mobile Apps (Duende)](https://duendesoftware.com/learn/best-practices-using-jwts-with-web-and-mobile-apps)
- [Secure Token Storage for Mobile Developers (Capgo)](https://capgo.app/blog/secure-token-storage-best-practices-for-mobile-developers/)
- [React Native FlatList Performance 2025 (RN Example)](https://reactnativeexample.com/react-native-flatlist-performance-issues-expert-solutions-2025/)
- [Expo vs Bare Workflow in 2025 (Godel Technologies)](https://www.godeltech.com/blog/expo-vs-bare-react-native-in-2025/)
- [OSS limits — Alibaba Cloud documentation](https://www.alibabacloud.com/help/en/oss/product-overview/limits)
- [Large media asset uploading with React Native (Medium)](https://ahartzog.medium.com/large-media-asset-uploading-with-react-native-multipart-with-retry-handling-22d0dc3cd94b)
