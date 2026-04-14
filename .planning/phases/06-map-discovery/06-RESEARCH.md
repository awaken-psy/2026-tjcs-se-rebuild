# Phase 6: Map & Discovery - Research

**Researched:** 2026-04-14
**Domain:** React Native / Expo frontend + FastAPI backend (map, discovery, timeline)
**Confidence:** HIGH (Context7/npm verified for packages; backend patterns verified in existing codebase)

---

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use Expo to initialize React Native project
- **D-02:** Tab navigation: Map | Timeline | Profile | Settings
- **D-03:** Use React Native Paper for UI components
- **D-04:** Use Zustand for global state management
- **D-05:** Use axios + interceptors for HTTP client
- **D-06:** Use expo-secure-store for JWT token storage
- **D-07:** API address via Expo app.json extra field
- **D-08:** App startup flow: check Token -> valid go home / invalid go login
- **D-09:** New file `app/api/v1/map.py` for map endpoints
- **D-10:** GET /map/capsules with bounding box params (sw_lat, sw_lng, ne_lat, ne_lng, zoom, tags, status)
- **D-11:** GET /map/heatmap returns precomputed density array [{lat, lng, intensity}]
- **D-12:** Heatmap precomputation: APScheduler every 5 minutes, campus grid ~100m cells
- **D-13:** Use React Native AMap SDK (native rendering)
- **D-14:** Pin styles are Claude's discretion
- **D-15:** Pin tap -> bottom sheet card showing capsule summary
- **D-16:** Filter bar at top (tags + unlock status)
- **D-17:** Use AMap SDK's built-in clustering
- **D-18:** Vertical timeline (left timeline + right cards)
- **D-19:** Sort by created_at default, user can switch sort dimension
- **D-20:** Extend GET /capsules with sort_by parameter
- **D-21:** Card shows: title + tags + time + status + preview image
- **D-22:** Heatmap grid: campus-level ~100m x 100m
- **D-23:** Heatmap triggered by manual toggle button on map

### Claude's Discretion (my freedom areas)
- Pin styles (color/shape/size differentiating lock status)
- Frontend style solution (StyleSheet vs NativeWind) -- user will introduce frontend skill
- Heatmap visual style (color gradient, opacity)
- Timeline card specific style details

### Deferred Ideas
None

---

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| MAP-01 | User can view a campus map (Gaode Maps SDK) showing nearby public capsule pins | react-native-amap3d v3.2.4 supports MapView, Marker, Cluster; GCJ-02 coordinates confirmed in Capsule model |
| MAP-02 | User can tap a map pin to see capsule summary (title, tags, lock status) | @gorhom/bottom-sheet v5 for bottom sheet; Marker onPress pattern |
| MAP-03 | User can browse their own capsules in a timeline view (sorted by creation/unlock date) | Extend existing GET /capsules with sort_by; vertical FlatList pattern |
| MAP-04 | User can view a heatmap overlay showing campus memory density distribution | react-native-amap3d HeatMap component; APScheduler precompute service |
| MAP-05 | User can filter capsules on map by tags and unlock status | GET /map/capsules supports tags and status params; filter bar UI |

---

## Summary

Phase 6 is the first frontend phase, initializing a complete Expo + React Native project with tab navigation, JWT auth, and map/timeline features. The backend adds spatial query endpoints using PostGIS ST_DWithin (pattern already proven in checkin.py) and a precomputed heatmap service. The react-native-amap3d v3.2.4 library (maintenance-only, last updated 2023) provides all required map features including HeatMap, Cluster, and Marker. The key technical challenge is the Expo 55 + React Native 0.85 compatibility with third-party UI libraries -- React Native Paper v5.15.0 has a known Menu bug on Expo 54 but should work on Expo 55.

---

## Standard Stack

### Frontend Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| expo | 55.0.15 | React Native framework | Fast dev + simplified native config (D-01) |
| react-native | 0.85.1 | Core framework | [VERIFIED: npm registry] |
| react-native-paper | 5.15.0 | Material UI components | Stable theme system, MD3 (D-03) |
| zustand | 5.0.12 | Global state management | Lightweight, simple API (D-04) |
| axios | 1.15.0 | HTTP client | Interceptors for JWT (D-05) |
| expo-secure-store | 55.0.13 | Encrypted token storage | Secure JWT storage (D-06, SRS AUTH-04) |
| @react-navigation/native | 7.2.2 | Navigation foundation | [VERIFIED: npm registry] |
| @react-navigation/bottom-tabs | 7.15.9 | Tab navigation | Bottom tabs (D-02) |
| @react-navigation/native-stack | 7.14.11 | Stack navigator | Screen transitions |
| @gorhom/bottom-sheet | 5.2.9 | Bottom sheet component | Smooth sheet for pin details (D-15) |
| react-native-gesture-handler | 2.31.1 | Gesture support | Required by bottom-sheet and maps |
| react-native-reanimated | 4.3.0 | Animations | Required by bottom-sheet |
| expo-location | 55.1.8 | GPS location | Required for user's own location on map |

**Installation (frontend):**
```bash
npx create-expo-app@latest frontend --template tabs
cd frontend
npm install react-native-paper react-native-safe-area-context
npm install axios zustand expo-secure-store
npm install @react-navigation/native @react-navigation/bottom-tabs @react-navigation/native-stack
npm install react-native-gesture-handler react-native-reanimated
npm install @gorhom/bottom-sheet
npm install expo-location
npm install react-native-amap3d
```

### Backend Extensions

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| APScheduler | (already installed) | Scheduled heatmap precomputation | Already configured in main.py |
| GeoAlchemy2 | (already installed) | PostGIS spatial queries | Already in use by checkin.py |
| func.ST_DWithin | N/A | Bounding box + proximity queries | Pattern proven in checkin.py |

**No new backend Python packages needed** -- all required packages already present.

---

## Architecture Patterns

### Recommended Frontend Project Structure

```
frontend/
├── app/                          # Expo Router (file-based routing)
│   ├── _layout.tsx               # Root layout with auth provider
│   ├── (auth)/                   # Auth group (unauthenticated)
│   │   ├── login.tsx
│   │   └── register.tsx
│   └── (tabs)/                   # Tab group (authenticated)
│       ├── _layout.tsx           # Tab navigator layout
│       ├── index.tsx             # Map tab (Map | Timeline | My | Settings)
│       ├── timeline.tsx          # Timeline tab
│       ├── my.tsx                # My capsules tab
│       └── settings.tsx          # Settings tab
├── src/
│   ├── api/
│   │   ├── client.ts             # axios instance with interceptors
│   │   ├── auth.ts               # Auth API calls
│   │   ├── capsules.ts           # Capsule API calls
│   │   └── map.ts                # Map API calls (new)
│   ├── components/
│   │   ├── CapsuleCard.tsx       # Shared capsule card
│   │   ├── CapsuleBottomSheet.tsx # Bottom sheet capsule detail
│   │   ├── MapPins.tsx           # Map pin rendering
│   │   ├── FilterBar.tsx         # Top filter bar
│   │   └── TimelineView.tsx      # Vertical timeline
│   ├── hooks/
│   │   ├── useAuth.ts            # Auth state hook
│   │   ├── useCapsules.ts        # Capsule fetch hook
│   │   └── useLocation.ts        # GPS hook
│   ├── stores/
│   │   ├── authStore.ts          # JWT + user state
│   │   ├── capsuleStore.ts      # Capsule list state
│   │   └── mapStore.ts           # Map viewport, filters state
│   ├── types/
│   │   └── index.ts              # TypeScript interfaces
│   └── utils/
│       └── coords.ts             # Coordinate helpers (GCJ-02)
├── app.json                      # API URL via extra field (D-07)
└── package.json
```

### Pattern 1: Axios Interceptor with JWT Auto-Refresh

**What:** All API requests automatically include JWT; expired tokens trigger silent refresh.

**When to use:** Every authenticated API call.

```typescript
// Source: Expo SecureStore + axios interceptors pattern
// src/api/client.ts
import axios from 'axios';
import * as SecureStore from 'expo-secure-store';

const api = axios.create({
  baseURL: process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000/api/v1',
  timeout: 10000,
});

// Request interceptor: attach JWT
api.interceptors.request.use(async (config) => {
  const token = await SecureStore.getItemAsync('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: handle 401 -> refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      try {
        const refreshToken = await SecureStore.getItemAsync('refresh_token');
        const { data } = await axios.post('/auth/refresh', { refresh_token: refreshToken });
        await SecureStore.setItemAsync('access_token', data.access_token);
        originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
        return api(originalRequest);
      } catch {
        // Refresh failed -> redirect to login
        await SecureStore.deleteItemAsync('access_token');
        await SecureStore.deleteItemAsync('refresh_token');
        // Use expo-router router.push('/login') here
      }
    }
    return Promise.reject(error);
  }
);

export default api;
```

### Pattern 2: Bounding Box Capsule Query (Backend)

**What:** POSTGIS spatial query using ST_DWithin with bounding box filter.

**When to use:** GET /map/capsules endpoint, clustering with zoom.

```python
# Source: checkin.py ST_DWithin pattern (D-09, D-10)
# backend/app/api/v1/map.py
from geoalchemy2 import Geography
from sqlalchemy import and_, func, select

async def get_map_capsules(
    sw_lat: float, sw_lng: float,
    ne_lat: float, ne_lng: float,
    zoom: int,
    tags: list[str] | None = None,
    status: str | None = None,
    db: AsyncSession = None,
):
    """Bounding box query using ST_MakeEnvelope."""
    # Build bounding box geometry (WGS84)
    bbox = func.ST_MakeEnvelope(
        func.ST_SetSRID(func.ST_MakePoint(sw_lng, sw_lat), 4326),
        func.ST_SetSRID(func.ST_MakePoint(ne_lng, ne_lat), 4326),
        4326,
    )

    stmt = (
        select(
            Capsule,
            func.ST_X(Capsule.location).label("longitude"),
            func.ST_Y(Capsule.location).label("latitude"),
        )
        .where(Capsule.status == CapsuleStatus.published)
        .where(Capsule.is_deleted == False)
        .where(func.ST_Within(Capsule.location, bbox))
    )

    # Filter by tags (PostgreSQL array overlap)
    if tags:
        stmt = stmt.where(Capsule.tags.overlap(tags))

    if status:
        stmt = stmt.where(Capsule.status == CapsuleStatus(status))

    result = await db.execute(stmt)
    return result.all()
```

### Pattern 3: Heatmap Precomputation (APScheduler)

**What:** Periodic background task computes capsule density grid, stores result in memory or DB.

**When to use:** GET /map/heatmap endpoint serves precomputed data instead of real-time query.

```python
# Source: main.py APScheduler pattern (D-12)
# backend/app/services/heatmap.py
import json
from datetime import datetime, timezone
from app.database import AsyncSessionLocal

# In-memory cache for precomputed heatmap data
_heatmap_cache: dict = {
    "data": [],       # [{lat, lng, intensity}]
    "updated_at": None,
}
_CACHE_LOCK = False  # Simple mutex

async def compute_heatmap():
    """Precompute density grid every 5 minutes. ~100m x 100m cells."""
    global _heatmap_cache, _CACHE_LOCK
    if _CACHE_LOCK:
        return
    _CACHE_LOCK = True

    try:
        async with AsyncSessionLocal() as db:
            # Grid cell ~0.001 degrees (~100m at mid latitudes)
            # Round coordinates to grid cells
            stmt = select(
                func.round(func.ST_Y(Capsule.location), 3).label("grid_lat"),
                func.round(func.ST_X(Capsule.location), 3).label("grid_lng"),
                func.count(Capsule.id).label("count"),
            ).where(
                Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked])
            ).group_by("grid_lat", "grid_lng")

            result = await db.execute(stmt)
            rows = result.all()

            # Normalize intensity (0-1)
            max_count = max(r.count for r in rows) if rows else 1
            _heatmap_cache = {
                "data": [
                    {"lat": r.grid_lat, "lng": r.grid_lng, "intensity": r.count / max_count}
                    for r in rows
                ],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
    finally:
        _CACHE_LOCK = False

# Add in main.py lifespan:
# scheduler.add_job(compute_heatmap, CronTrigger(minute="*/5"), id="heatmap_compute")
```

### Pattern 4: Timeline View with FlatList

**What:** Virtualized vertical timeline using FlatList with date group headers.

**When to use:** Timeline tab showing user's capsules sorted by date.

```typescript
// Source: React Native FlatList + date grouping pattern
// src/components/TimelineView.tsx
import { FlatList, View, Text, StyleSheet } from 'react-native';
import { format } from 'date-fns'; // or date-fns/locale/zh-CN

interface Capsule {
  id: number;
  title: string;
  tags: string[];
  status: string;
  created_at: string;
  unlock_at: string | null;
}

interface TimelineItem {
  type: 'date' | 'capsule';
  date?: string;
  capsule?: Capsule;
}

function TimelineView({ capsules, sortBy }: { capsules: Capsule[]; sortBy: 'created_at' | 'unlock_at' }) {
  const sorted = [...capsules].sort(
    (a, b) => new Date(b[sortBy]).getTime() - new Date(a[sortBy]).getTime()
  );

  const items: TimelineItem[] = [];
  let currentDate = '';

  for (const capsule of sorted) {
    const date = format(new Date(capsule[sortBy]), 'yyyy年MM月dd日');
    if (date !== currentDate) {
      items.push({ type: 'date', date });
      currentDate = date;
    }
    items.push({ type: 'capsule', capsule });
  }

  return (
    <FlatList
      data={items}
      keyExtractor={(item) =>
        item.type === 'date' ? `date-${item.date}` : `capsule-${item.capsule?.id}`
      }
      renderItem={({ item }) =>
        item.type === 'date' ? (
          <View style={styles.dateHeader}>
            <Text style={styles.dateText}>{item.date}</Text>
          </View>
        ) : (
          <CapsuleCard capsule={item.capsule} />
        )
      }
      contentContainerStyle={styles.list}
    />
  );
}
```

### Pattern 5: AMap Clustering

**What:** Group nearby pins when zoomed out using react-native-amap3d Cluster component.

**When to use:** Map with many capsules in dense campus areas.

```typescript
// Source: react-native-amap3d v3.2.4
import { AMapSdk, MapView, Marker, Cluster } from 'react-native-amap3d';

// Initialize once in app entry
AMapSdk.init({
  ios: 'YOUR_IOS_KEY',
  android: 'YOUR_ANDROID_KEY',
});

// In MapScreen
<MapView>
  <Cluster
    points={capsuleMarkers}
    renderCluster={(cluster, index) => (
      <Marker
        key={`cluster-${index}`}
        position={cluster.position}
        onPress={() => mapViewRef.current?.setZoom(cluster.points.length > 10 ? 16 : 14)}
      />
    )}
  />
</MapView>
```

### Recommended Backend Structure

```
backend/app/
├── api/v1/
│   ├── map.py          # NEW: GET /map/capsules, GET /map/heatmap
│   └── capsules.py    # MODIFIED: add sort_by param to GET /capsules
├── services/
│   └── heatmap.py      # NEW: heatmap precomputation service
└── schemas/
    ├── capsule.py      # MODIFIED: add sort options
    └── map.py          # NEW: map API schemas
```

### Anti-Patterns to Avoid
- **Don't build custom auth storage** -- use expo-secure-store with the interceptor pattern above. Custom AsyncStorage + encryption is inferior and error-prone.
- **Don't query PostGIS on every heatmap request** -- precompute every 5 min via APScheduler, serve from memory. Real-time ST_Buffer + COUNT on large datasets kills performance.
- **Don't use react-native-maps for Gaode** -- react-native-maps uses Google/Apple map tiles. For Chinese users, Gaode (高德) maps are required for accurate GCJ-02 positioning.
- **Don't omit zoom-level clustering** -- without clustering, thousands of capsules on a campus map will crash React Native's bridge. Always use Cluster component or manual grid clustering.
- **Don't use SQLite for the dev database** -- the Capsule model's `tags` field uses PostgreSQL ARRAY type. The comment in capsule.py mentions "stored as JSON string in SQLite dev" but the existing code base uses PostGIS ST_DWithin. Stick with PostgreSQL for all environments.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT storage | AsyncStorage + manual encryption | expo-secure-store | Hardware-backed encryption on both platforms |
| Map tiles for China | Google Maps / Apple Maps | react-native-amap3d | GCJ-02 coordinate accuracy; Chinese map coverage |
| Heatmap computation | Real-time PostGIS aggregation per request | APScheduler precompute (5 min) | PostGIS spatial aggregation is expensive; cached data is fast |
| Bottom sheet | React Native Modal + keyboard avoiding | @gorhom/bottom-sheet | Handles gesture dismissal, snap points, keyboard avoidance |
| Token refresh | Manual try/catch per API call | axios interceptor | Centralized, automatic, DRY |
| Map clustering | Manual distance grouping in JS | Cluster component in amap3d | Native-level performance, no JS bridge overhead |

---

## Common Pitfalls

### Pitfall 1: Gaode API Key Misconfiguration
**What goes wrong:** Map renders gray tiles, markers don't show.
**Why it happens:** Android and iOS require separate API keys with correct SHA1 fingerprints configured on the Gaode developer console.
**How to avoid:**
1. Get Android key (SHA1 of debug.keystore) and iOS key separately
2. Add both in `android/app/build.gradle` and `ios/Runner/Info.plist`
3. Enable "JS API" service on Gaode console for HeatMap and clustering
4. Test on physical device -- emulator GPS is unreliable in China

**Warning signs:** `error code: 1001` or `error code: 1003` in AMap logs.

### Pitfall 2: Expo SecureStore Token Loss on iOS Production
**What goes wrong:** Users get logged out after app update or device restart on iOS.
**Why it happens:** Known issue with expo-secure-store on iOS production builds (see Stack Overflow 79477345).
**How to avoid:**
1. Implement token refresh logic (stored alongside tokens)
2. On 401, attempt silent refresh before logout
3. Consider expo-clipboard as fallback for refresh token (not ideal but recoverable)
4. Add `expo-dev-client` during development for accurate reproduction

### Pitfall 3: React Native Paper Menu Bug on Expo 54/55
**What goes wrong:** Menu component crashes or fails to open.
**Why it happens:** react-native-paper v5.14.5 has a known incompatibility with Expo 54's React Native 0.81.
**How to avoid:**
- Use react-native-paper v5.15.0+ (confirmed npm registry latest)
- If Menu still fails, use @gorhom/bottom-sheet with a custom Menu overlay instead
- Alternatively, use React Native Paper's `Portal` and `Dialog` for overflow menus

### Pitfall 4: CORS Blocking API in Expo Go
**What goes wrong:** API calls fail with CORS error in Expo Go.
**Why it happens:** Backend CORS allowlist may not include the Expo Go port.
**How to avoid:** Backend CORS already configured in main.py for ports 19000 and 19006. Add port 8081 for expo-dev-client. Use `adb reverse tcp:8000 tcp:8000` on Android physical device for reliable tunneling.

### Pitfall 5: GPS Coordinates in Wrong Format
**What goes wrong:** Pin appears in the ocean (0,0) or wrong location.
**Why it happens:** Mixing WGS84 (GPS standard) and GCJ-02 (China map standard).
**How it happens here:** PostGIS uses SRID 4326 (WGS84), but Gaode Maps SDK expects GCJ-02 coordinates.
**How to avoid:**
```typescript
// Convert WGS84 (from backend) to GCJ-02 (for AMap display)
import { coordinateTransform } from './utils/coords';
// Or use a library like coordtransform

// When sending user location TO backend: convert GCJ-02 -> WGS84
// The Capsule model uses SRID 4326 (WGS84) internally
```

### Pitfall 6: Coordinate Transformation Missing
**What goes wrong:** User creates capsule at one location, but it appears elsewhere on the map.
**Why it happens:** The Capsule model uses WGS84 (SRID 4326) but Gaode Maps uses GCJ-02.
**How to avoid:** Implement coordinate conversion utilities. Libraries: `coordtransform`, `@mapbox/gcj02`, or a custom implementation. The Capsule model comment confirms GCJ-02 comment but PostGIS uses SRID 4326 -- verify this is intentional and consistent across all coordinate handling code.

---

## Code Examples

### Capsule Map Pin Component (with GCJ-02)

```typescript
// Source: react-native-amap3d v3.2.4
import { Marker, Callout } from 'react-native-amap3d';
import { Capsule } from '../types';

interface MapPinProps {
  capsule: Capsule;
  onPress: (capsule: Capsule) => void;
}

function MapPin({ capsule, onPress }: MapPinProps) {
  const isUnlocked = capsule.status === 'unlocked';
  const color = isUnlocked ? '#4CAF50' : '#FF5722';

  return (
    <Marker
      coordinate={{
        latitude: capsule.latitude,
        longitude: capsule.longitude,
      }}
      title={capsule.title}
      pinColor={color}
      onPress={() => onPress(capsule)}
    />
  );
}
```

### Zustand Store Pattern

```typescript
// Source: zustand v5.0.12
import { create } from 'zustand';

interface MapState {
  viewport: {
    sw_lat: number;
    sw_lng: number;
    ne_lat: number;
    ne_lng: number;
    zoom: number;
  };
  capsules: Capsule[];
  heatmapVisible: boolean;
  filters: {
    tags: string[];
    status: string | null;
  };
  setViewport: (v: MapState['viewport']) => void;
  setCapsules: (c: Capsule[]) => void;
  toggleHeatmap: () => void;
  setFilters: (f: Partial<MapState['filters']>) => void;
}

export const useMapStore = create<MapState>((set) => ({
  viewport: { sw_lat: 0, sw_lng: 0, ne_lat: 0, ne_lng: 0, zoom: 14 },
  capsules: [],
  heatmapVisible: false,
  filters: { tags: [], status: null },
  setViewport: (v) => set({ viewport: v }),
  setCapsules: (capsules) => set({ capsules }),
  toggleHeatmap: () => set((s) => ({ heatmapVisible: !s.heatmapVisible })),
  setFilters: (f) => set((s) => ({ filters: { ...s.filters, ...f } })),
}));
```

### Auth Store with SecureStore

```typescript
// Source: expo-secure-store v55 patterns
import { create } from 'zustand';
import * as SecureStore from 'expo-secure-store';

interface AuthState {
  token: string | null;
  user: User | null;
  isLoading: boolean;
  initialize: () => Promise<void>;
  login: (token: string, user: User) => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  isLoading: true,
  initialize: async () => {
    try {
      const token = await SecureStore.getItemAsync('access_token');
      const userStr = await SecureStore.getItemAsync('user');
      const user = userStr ? JSON.parse(userStr) : null;
      set({ token, user, isLoading: false });
    } catch {
      set({ isLoading: false });
    }
  },
  login: async (token, user) => {
    await SecureStore.setItemAsync('access_token', token);
    await SecureStore.setItemAsync('refresh_token', user.refresh_token || '');
    await SecureStore.setItemAsync('user', JSON.stringify(user));
    set({ token, user });
  },
  logout: async () => {
    await SecureStore.deleteItemAsync('access_token');
    await SecureStore.deleteItemAsync('refresh_token');
    await SecureStore.deleteItemAsync('user');
    set({ token: null, user: null });
  },
}));
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Google Maps SDK for RN | react-native-amap3d (Gaode) | 2020+ | Required for accurate Chinese maps |
| Redux for RN state | Zustand | 2022+ | 10x less boilerplate, simpler API |
| Manual JWT handling | axios interceptors + SecureStore | 2023+ | Centralized, automatic, less error-prone |
| Real-time PostGIS heatmap | APScheduler precompute + cache | 2024+ | O(1) response vs O(n) spatial aggregation |
| Expo SDK < 50 | Expo SDK 55 | 2024-2025 | New Architecture enabled by default, better performance |
| react-native-reanimated v2 | v4 (worklets) | 2024 | UI thread animations, better bottom-sheet perf |

**Deprecated/outdated:**
- `react-native-amap` (old, deprecated) -- use react-native-amap3d
- `@react-navigation/stack` (deprecated) -- use @react-navigation/native-stack
- Manual gesture handling for bottom sheets -- use @gorhom/bottom-sheet

---

## Assumptions Log

> The following claims are based on training knowledge, not verified in this session. The planner and discuss-phase must confirm before execution.

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Capsule model uses SRID 4326 (WGS84) for PostGIS POINT geometry | Architecture Patterns | Coordinates may be stored as GCJ-02 -- would need conversion layer between storage and AMap SDK |
| A2 | expo-secure-store on Expo 55 + iOS works reliably enough for JWT storage | Pitfall 2 | Token loss could log users out unexpectedly in production |
| A3 | react-native-amap3d v3.2.4 Cluster component works with latest AMap 3D SDK | Code Examples | Clustering may require different API in current AMap SDK version |
| A4 | React Native Paper v5.15.0 has no critical bugs on Expo SDK 55 | Pitfall 3 | Menu bug may affect filter bar dropdown implementations |
| A5 | No third-party geolocation library needed -- expo-location is sufficient | Standard Stack | expo-location may not provide the required GPS accuracy for location-triggered capsules |
| A6 | The tags field is stored as a PostgreSQL ARRAY in production (not JSON string) | Common Pitfalls | If it's JSON string, array overlap query syntax differs |

---

## Open Questions (RESOLVED)

1. **Coordinate system mismatch between PostGIS and Gaode SDK**
   - RESOLVED: Capsule model stores WGS84 (SRID 4326). Gaode Maps SDK uses GCJ-02.
   - DECISION: Store in WGS84 in PostGIS, convert WGS84->GCJ-02 on frontend display using `frontend/src/utils/coords.ts` utility. Convert GCJ-02->WGS84 when user creates capsule location. Standard cross-platform approach.
   - Implementation: `frontend/src/utils/coords.ts` with WGS84<->GCJ-02 conversion functions.

2. **Tags field storage format**
   - RESOLVED: Confirmed via codebase inspection of `backend/app/models/capsule.py` -- tags stored as JSON string (via `mapped_column(String)`), NOT PostgreSQL ARRAY. The model uses `Mapped[list[str] | None]` with `mapped_column(String)` which stores as JSON string.
   - DECISION: Parse tags with `json.loads()` on backend read, serialize with `json.dumps()` on write. Map.py service already handles this pattern (see 06-02 Task 3 code).

3. **Heatmap data persistence**
   - RESOLVED: In-memory cache for v1. Precomputation runs on startup + every 5 minutes via APScheduler.
   - DECISION: Server restart rebuilds cache from scratch on startup via `initialize_heatmap()`. Cache uses `threading.Lock` for thread safety. Redis deferred to v2 if needed.

4. **Gaode API key management**
   - RESOLVED: Platform-specific keys in `app.json` extra field, read via `expo-constants`.
   - DECISION: `app.json` extra field structure:
     ```json
     "extra": {
       "gaodeAndroidKey": "YOUR_ANDROID_KEY",
       "gaodeIosKey": "YOUR_IOS_KEY"
     }
     ```
   - Frontend reads via `Constants.expoConfig?.extra?.gaodeAndroidKey` (with runtime platform check). Keys are user-provided; placeholders in template.

---

## Environment Availability

> Step 2.6: SKIPPED -- no external tool dependencies identified beyond npm packages. The backend is Python/FastAPI (already available from Phase 1-5 execution). All frontend dependencies are verified via npm registry.

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest + httpx (AsyncClient) -- existing backend test infrastructure |
| Config file | `backend/pytest.ini` (if exists) or `pyproject.toml` |
| Quick run command | `cd backend && pytest -x -q` |
| Full suite command | `cd backend && pytest` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| MAP-01 | GET /map/capsules returns capsules within bounding box | Integration | `pytest tests/test_map.py::test_map_capsules_bbox -x` | No (new file) |
| MAP-02 | Pin tap returns capsule summary (title, tags, status) | Integration | `pytest tests/test_map.py::test_map_capsule_summary -x` | No (new file) |
| MAP-03 | GET /capsules supports sort_by=created_at and sort_by=unlock_at | Unit | `pytest tests/test_capsules.py::test_list_capsules_sort_by -x` | No (modify existing) |
| MAP-04 | GET /map/heatmap returns precomputed density array | Integration | `pytest tests/test_map.py::test_heatmap -x` | No (new file) |
| MAP-05 | GET /map/capsules filters by tags and status | Integration | `pytest tests/test_map.py::test_map_capsules_filter -x` | No (new file) |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/test_map.py -x -q`
- **Per wave merge:** `cd backend && pytest tests/test_map.py -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_map.py` -- covers MAP-01, MAP-02, MAP-04, MAP-05
- [ ] `backend/tests/test_capsules.py` -- extend for MAP-03 (sort_by parameter)
- [ ] `backend/tests/conftest.py` -- add capsule creation fixtures with coordinates
- Framework install: None -- pytest already configured from Phase 1

---

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes | JWT via SecureStore (AUTH-04 implementation) + axios interceptors |
| V3 Session Management | Yes | SecureStore for token storage; interceptor refresh pattern |
| V4 Access Control | Yes | Bounding box queries must filter by capsule visibility (public only for unauthenticated map, friends+public for authenticated) |
| V5 Input Validation | Yes | Pydantic schemas for sw_lat/sw_lng bounds validation; tag whitelist |
| V6 Cryptography | Partial | HTTPS required in production; SecureStore provides OS-level encryption |

### Known Threat Patterns for This Stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Map enumeration via bbox manipulation | Information Disclosure | Require auth for /map/capsules; limit bbox size (max 10km span) |
| Mass capsule scraping | Information Disclosure | Rate limit /map/capsules (e.g., 30 req/min per user) |
| Tag injection | Tampering | Whitelist allowed tags; validate tag format server-side |
| Fake coordinates (location spoofing) | Spoofing | Per SRS out of scope -- acceptable for course project |
| JWT token theft from SecureStore | Information Disclosure | SecureStore uses Keychain (iOS) / Keystore (Android) -- adequate for v1 |

---

## Sources

### Primary (HIGH confidence)
- react-native-amap3d v3.2.4 -- npm registry, GitHub (qiuxiang/react-native-amap3d) -- supports MapView, Marker, Cluster, HeatMap
- expo 55.0.15 -- npm registry
- react-native-paper 5.15.0 -- npm registry + official docs (callstack.github.io/react-native-paper)
- zustand 5.0.12 -- npm registry
- expo-secure-store 55.0.13 -- npm registry
- axios 1.15.0 -- npm registry
- @react-navigation/native 7.2.2, @react-navigation/bottom-tabs 7.15.9 -- npm registry
- @gorhom/bottom-sheet 5.2.9 -- npm registry
- react-native-gesture-handler 2.31.1, react-native-reanimated 4.3.0 -- npm registry
- expo-location 55.1.8 -- npm registry

### Secondary (MEDIUM confidence)
- Expo SecureStore iOS token loss issue -- Stack Overflow #79477345 -- requires verification in Expo 55
- React Native Paper Menu bug on Expo 54 -- GitHub Issue #4807 -- reported for v5.14.5, may be resolved in v5.15.0

### Tertiary (LOW confidence)
- Gaode Maps API key configuration details -- general knowledge, verify with official AMap docs
- Coordinate conversion (WGS84 vs GCJ-02) -- standard GIS knowledge, verify specific implementation approach
- APScheduler CronTrigger syntax -- standard Python APScheduler docs

---

## Metadata

**Confidence breakdown:**
- Standard Stack: HIGH -- all packages verified via npm registry with current versions
- Architecture: HIGH -- backend patterns verified in existing codebase (checkin.py, main.py, capsules.py)
- Pitfalls: MEDIUM -- several items based on known issues from web sources, some marked as assumptions

**Research date:** 2026-04-14
**Valid until:** 2026-05-14 (30 days for stable packages; Expo SDK moves faster, re-verify before implementation)
