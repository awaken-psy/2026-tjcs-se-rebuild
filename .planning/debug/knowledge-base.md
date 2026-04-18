# GSD Debug Knowledge Base

Resolved debug sessions. Used by `gsd-debugger` to surface known-pattern hypotheses at the start of new investigations.

---

## auth-redirect-401 — Auth redirect and error handling for new users
- **Date:** 2026-04-15
- **Error patterns:** 401, redirect, login, axios, isAuthenticated, initialRouteName, detail, React child, object
- **Root cause:** Two issues: 1) unstable_settings.initialRouteName forced (tabs) route before auth check completed, 2) Backend error response has nested detail object that frontend tried to render as React child
- **Fix:** 1) Removed initialRouteName and added auth guard useEffect with router.replace, 2) Changed error extraction to check if detail is string or object
- **Files changed:** frontend/app/_layout.tsx, frontend/app/(auth)/login.tsx

---

## register-helper-text-object-error — Pydantic validation error rendering in React
- **Date:** 2026-04-15
- **Error patterns:** React child, object, HelperText, Pydantic, validation, detail, type/loc/msg/input/ctx
- **Root cause:** Pydantic validation errors return array of objects `[{type, loc, msg, input, ctx}]`, but frontend assigned this directly to error state and rendered in `<HelperText>`, causing "Objects are not valid as a React child" error
- **Fix:** Added error format handling - check if detail is string (use directly), array (extract `msg` from first element), or fallback to generic message
- **Files changed:** frontend/app/(auth)/register.tsx
---

## logout-redirect-issue — Logout redirect crash and 401 on unauthenticated API calls
- **Date:** 2026-04-15
- **Error patterns:** logout, redirect, App exit, crash, 401, isAuthenticated, router.replace, router.push, fetchCapsules, segments
- **Root cause:** Two issues: 1) router.replace in Android caused app exit/crash during logout redirect, 2) MapScreen fetched capsules without checking isAuthenticated, causing 401 when user not logged in
- **Fix:** 1) Use router.push instead of router.replace for better Android compatibility, 2) Add isAuthenticated check before fetchCapsules in MapScreen, 3) Hide header in (auth) group to prevent back button showing on login page
- **Files changed:** frontend/app/_layout.tsx, frontend/app/(tabs)/index.tsx, frontend/app/(auth)/_layout.tsx
---

## map-pins-not-showing — Map viewport location mismatch with test data
- **Date:** 2026-04-15
- **Error patterns:** map, pins, not showing, viewport, bbox, coordinates, empty capsules, location, Beijing, Shanghai
- **Root cause:** Map viewport default was changed from Beijing to Shanghai in an uncommitted change, but test capsule fixtures still used Beijing coordinates, causing bbox queries to return empty results since no capsules existed within the Shanghai viewport area
- **Fix:** Updated all test fixtures across 10 test files to use Shanghai coordinates (Tongji University Jiading Campus: 31.2844, 121.2147) matching the viewport default
- **Files changed:** backend/tests/conftest.py, backend/tests/test_map.py, backend/tests/test_capsules.py, backend/tests/test_bookmarks.py, backend/tests/test_comments.py, backend/tests/test_likes.py, backend/tests/test_reports.py, backend/tests/test_media.py, backend/tests/test_media_e2e.py, backend/tests/test_rate_limit.py

---

## register-error-prompts — Register form lacks field-level validation and real-time error feedback
- **Date:** 2026-04-18
- **Error patterns:** register, validation, error prompts, real-time, field-level, HelperText, form feedback, user experience
- **Root cause:** register.tsx lacked per-field error states and real-time validation. Only had a single global `error` state that showed one error message at the bottom of the form, making it unclear which field had the problem. Validation only occurred on form submission or code request, not during input.
- **Fix:** Implemented comprehensive field-level validation system: 1) Added per-field error states (emailError, phoneError, codeError, passwordError, displayNameError), 2) Created real-time validation functions that return error messages, 3) Updated input change handlers to validate on each keystroke, 4) Added field-level HelperText components below each input showing specific errors, 5) Improved error messages to be more specific and user-friendly, 6) Updated error handlers to set appropriate field-level errors instead of global error
- **Files changed:** frontend/app/(auth)/register.tsx

---

## reset-password-error-prompts — Reset password frontend ignores structured error codes
- **Date:** 2026-04-18
- **Error patterns:** reset-password, error codes, error prompts, ACCOUNT_NOT_FOUND, INVALID_CODE, WEAK_PASSWORD, frontend error handling
- **Root cause:** Frontend error handling in reset-password.tsx ignored the structured error codes returned by backend, only using generic detail messages or fallback strings
- **Fix:** Added getErrorMessage function that maps backend error codes (ACCOUNT_NOT_FOUND, INVALID_CODE, WEAK_PASSWORD) to specific Chinese error messages, with fallback to detail message or generic error if code not found
- **Files changed:** frontend/app/(auth)/reset-password.tsx

---

## app-startup-failure — Development build cached outdated dev server IP address
- **Date:** 2026-04-18
- **Error patterns:** Unable to load script, dev server, IP address, cached, Metro bundler, adb reverse, port forwarding, development build
- **Root cause:** The development build on device cached the old dev server IP address (175.27.0.70:8081). When the university WLAN IP changed to 100.78.158.71, the cached URL became invalid. Metro bundler worked correctly, but the device couldn't connect because the bundled app had the old IP hardcoded in the development build.
- **Fix:** Rebuilt the development build to clear the cached URL. ADB port forwarding (tcp:8081) was also implemented as a preventive measure to route device's localhost to dev server's localhost, making connections independent of IP changes in the future.
- **Files changed:** frontend/scripts/start-with-logs.sh (added adb reverse tcp:8081 tcp:8081 for future prevention)

---

## geolocation-module-not-resolved — Wrong geolocation package and incorrect MapView API usage
- **Date:** 2026-04-18
- **Error patterns:** Unable to resolve, @react-native-community/geolocation, module, setCameraPosition, TypeError, is not a function, MapView, moveCamera, expo-location
- **Root cause:** Two issues: 1) Code imported non-existent @react-native-community/geolocation package instead of installed expo-location, 2) Code called setCameraPosition() on MapView ref, but react-native-amap3d only exposes moveCamera() method with signature moveCamera(cameraPosition: CameraPosition, duration = 0)
- **Fix:** 1) Changed import to expo-location, 2) Updated getCurrentLocation to use expo-location's async API (getCurrentPositionAsync, requestForegroundPermissionsAsync), 3) Fixed camera movement to use moveCamera() with duration parameter, 4) Renamed local interface to avoid naming conflict
- **Files changed:** frontend/app/create-capsule.tsx

---
