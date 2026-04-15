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
