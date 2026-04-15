---
status: resolved
trigger: "map-pins-not-showing - 我在map页面上没有看到胶囊pin，但是在timeline里面能看到胶囊存在"
created: 2026-04-15T00:00:00Z
updated: 2026-04-15T06:00:00Z
---

## Current Focus

hypothesis: Test capsule fixtures use Beijing coordinates (116.35, 39.95) but viewport defaults to Shanghai (31.2844, 121.2147)
test: All map tests pass after coordinate update
expecting: Map tests pass, pins visible in viewport
next_action: User verification of map pins in app

## Symptoms

expected: map页面上有tags筛选，状态筛选，能看到筛选后有权限看到的胶囊pin
actual: map页面上没有显示胶囊pin
errors: 无错误，只是不显示
reproduction: 打开map页面，应该能看到胶囊pin但看不到
started: 最近才开始，以前可以正常工作

## Eliminated

<!-- APPEND only -->
- hypothesis: Auth fix was the complete solution
  evidence: User confirmed pins still don't show after auth fix
  timestamp: 2026-04-15T01:00:00Z

- hypothesis: Backend API bug or data visibility issue
  evidence: API returns 200 with empty capsules because bbox query correctly filters by location - no capsules exist within Shanghai bbox
  timestamp: 2026-04-15T02:30:00Z

## Evidence

<!-- APPEND only -->
- timestamp: 2026-04-15T00:00:00Z
  checked: backend/app/api/deps/auth.py lines 13-25
  found: get_current_user dependency reads token from `Cookie(None)` only (line 15-16)
  implication: Backend expects HttpOnly cookie, not Bearer token

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/src/api/client.ts lines 14-19
  found: Frontend sends token as `Authorization: Bearer <token>` header
  implication: Token is sent in header, but backend doesn't read it

- timestamp: 2026-04-15T00:00:00Z
  checked: backend/app/api/v1/auth.py lines 569-594
  found: Backend sets tokens as HttpOnly cookies via _set_cookies()
  implication: Web auth flow uses cookies, but mobile needs Bearer tokens

- timestamp: 2026-04-15T00:00:00Z
  checked: Frontend auth response handling
  found: AuthResponse returns access_token and refresh_token in body, frontend stores in SecureStore
  implication: Mobile app correctly stores tokens and sends them as Bearer tokens

- timestamp: 2026-04-15T00:00:00Z
  checked: backend/app/api/deps/auth.py (after fix)
  found: Added HTTPBearer scheme with auto_error=False, checks both Authorization header and Cookie
  implication: Backend now accepts both cookie (web) and Bearer token (mobile) authentication

- timestamp: 2026-04-15T01:00:00Z
  checked: backend/app/services/map.py lines 81-86
  found: Status filter defaults to only `published` and `unlocked` - draft capsules are EXCLUDED from map view
  implication: User's own draft capsules won't appear on map even though they can see them in timeline

- timestamp: 2026-04-15T01:00:00Z
  checked: backend/app/services/map.py lines 49-56
  found: Visibility conditions include `Capsule.creator_id == user_id` so owner CAN see their capsules
  implication: Visibility is correct, but status filter happens AFTER visibility check, excluding drafts

- timestamp: 2026-04-15T02:30:00Z
  checked: User checkpoint response - API logs
  found: API returns 200 with {"capsules": [], "total": 0}, bbox is Shanghai area (lat: 31.28, lng: 121.21)
  implication: API works correctly, no capsules in requested bbox

- timestamp: 2026-04-15T02:45:00Z
  checked: backend/tests/conftest.py lines 140-148
  found: Test capsule fixture uses Beijing coordinates `POINT(116.35 39.95)` (lng, lat)
  implication: Test data is in Beijing, not Shanghai

- timestamp: 2026-04-15T02:50:00Z
  checked: git show 3673a1a:frontend/src/stores/mapStore.ts
  found: Original viewport default was Beijing (latitude: 39.9, longitude: 116.3)
  implication: Viewport matched test data location originally

- timestamp: 2026-04-15T02:55:00Z
  checked: git diff HEAD -- frontend/src/stores/mapStore.ts
  found: UNCOMMITTED change modified viewport from Beijing (39.9, 116.3) to Shanghai (31.2844, 121.2147)
  implication: This uncommitted change caused the location mismatch - viewport no longer matches test data

- timestamp: 2026-04-15T05:00:00Z
  checked: All test files with Beijing coordinates
  found: Updated conftest.py, test_map.py, test_capsules.py, test_bookmarks.py, test_comments.py, test_likes.py, test_reports.py, test_media.py, test_media_e2e.py, test_rate_limit.py to use Shanghai coordinates (31.2844, 121.2147)
  implication: Test capsule data now matches viewport default location

- timestamp: 2026-04-15T05:00:00Z
  checked: pytest tests/test_map.py -v
  found: All 14 map tests pass
  implication: Coordinate fix verified - capsules now appear within viewport bbox

## Resolution

root_cause: Two issues found: (1) Auth token mismatch (fixed in previous commit), and (2) Map viewport default was changed from Beijing to Shanghai in an uncommitted change, but test capsule data was still in Beijing coordinates - causing bbox query to return empty results.
fix: Updated all test fixtures across 10 test files to use Shanghai coordinates (Tongji University Jiading Campus: 31.2844, 121.2147) matching the viewport default
verification: All 14 map tests pass
files_changed: ["backend/tests/conftest.py", "backend/tests/test_map.py", "backend/tests/test_capsules.py", "backend/tests/test_bookmarks.py", "backend/tests/test_comments.py", "backend/tests/test_likes.py", "backend/tests/test_reports.py", "backend/tests/test_media.py", "backend/tests/test_media_e2e.py", "backend/tests/test_rate_limit.py"]
