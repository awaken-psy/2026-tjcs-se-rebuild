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
