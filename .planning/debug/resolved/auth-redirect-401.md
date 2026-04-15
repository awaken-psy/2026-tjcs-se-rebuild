---
status: resolved
trigger: "auth-redirect-401"
created: 2026-04-15T00:00:00Z
updated: 2026-04-15T12:45:00Z
---

## Current Focus

hypothesis: FIXED - Error handling now properly extracts string from nested error object
test: User needs to verify login error messages display correctly
expecting: Error messages should show as text, not cause React rendering error
next_action: Wait for user verification

## Symptoms

expected: 新用户进入 app 应该重定向到 login 页面
actual: 直接进入 map 页面，API 请求返回 401
errors: ERROR  Failed to fetch map capsules: [AxiosError: Request failed with status code 401]
reproduction: 1) 在手机应用设置中清除所有应用数据 2) 打开 app 3) 观察：没有重定向到 login，直接进入 map 页面 4) 控制台显示 401 错误
started: 从未正常工作过，一直存在此问题

## Eliminated

- hypothesis: Auth store returns wrong isAuthenticated state
  evidence: Auth store logic is correct - for new users with no access_token, it sets isAuthenticated: false
  timestamp: 2026-04-15T00:00:00Z

- hypothesis: useAuth hook has incorrect logic
  evidence: useAuth is a simple wrapper around useAuthStore with no additional logic
  timestamp: 2026-04-15T00:00:00Z

## Evidence

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/app/_layout.tsx
  found: |
    - `unstable_settings.initialRouteName: '(tabs)'` is set (line 19-21)
    - This is a static build-time configuration
    - RootLayoutNav returns null when isLoading: true
    - Conditional rendering uses key={authKey} to force re-render
  implication: Expo Router initializes navigation to (tabs) before auth check completes

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/src/stores/authStore.ts
  found: |
    - Initial state: isLoading: true, isAuthenticated: false
    - initialize() is async and checks SecureStore
    - For new users, correctly sets isAuthenticated: false
  implication: Auth store logic is correct; issue is in navigation layer

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/src/hooks/useAuth.ts
  found: Simple wrapper around useAuthStore
  implication: No additional logic that could cause issues

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/app/(tabs)/index.tsx
  found: Map screen calls fetchCapsules() when map loads, which triggers API call
  implication: The 401 error confirms (tabs) route is being loaded instead of (auth)

- timestamp: 2026-04-15T00:00:00Z
  checked: frontend/app/(auth)/login.tsx
  found: After login, setUser() is called and comment says "Navigation happens automatically via _layout.tsx"
  implication: The layout is expected to handle auth-based navigation, but initial route is wrong

- timestamp: 2026-04-15T12:30:00Z
  checked: backend/app/api/v1/auth.py (login endpoint)
  found: |
    - Backend uses ErrorResponse.model_dump() for error details
    - Example: `detail=ErrorResponse(detail="Invalid credentials", code="INVALID_CREDENTIALS").model_dump()`
    - This results in JSON: `{"detail": {"detail": "Invalid credentials", "code": "INVALID_CREDENTIALS"}}`
    - The outer "detail" key contains an object, not a string
  implication: Frontend error extraction `err.response?.data?.detail` gets an object, not a string

- timestamp: 2026-04-15T12:30:00Z
  checked: frontend/app/(auth)/login.tsx (error handling)
  found: |
    - Line 24: `setError(err.response?.data?.detail || 'Login failed')`
    - This extracts `response.data.detail` which is `{detail: "...", code: "..."}`
    - HelperText component tries to render this object as React child
  implication: Causes error "Objects are not valid as a React child (found: object with keys {detail, code, field})"

## Resolution

root_cause_issue_1: |
  The `unstable_settings.initialRouteName: '(tabs)'` in frontend/app/_layout.tsx sets 
  the initial navigation state to (tabs) at build time. This happens BEFORE the auth 
  check in RootLayoutNav completes. The conditional Stack.Screen rendering based on 
  isAuthenticated cannot override this pre-initialized navigation state. As a result, 
  new users are navigated to (tabs) route immediately, where the Map component mounts 
  and makes API calls that fail with 401.
  STATUS: FIXED

root_cause_issue_2: |
  Backend auth endpoints return error responses with nested structure:
  `{"detail": {"detail": "message", "code": "ERROR_CODE"}}`
  
  The frontend login.tsx extracts `err.response?.data?.detail` which gets the inner
  object `{detail: "...", code: "..."}` instead of the string message. This object
  is then passed to HelperText component which tries to render it as a React child,
  causing: "Objects are not valid as a React child (found: object with keys {detail, code, field})"
  STATUS: FIXED

fix: |
  Issue 1 (auth redirect):
  1. Removed `unstable_settings.initialRouteName: '(tabs)'` entirely
  2. Added `useRouter` and `useSegments` imports from expo-router
  3. Implemented auth guard useEffect:
     - If !isAuthenticated && !inAuthGroup → router.replace('/login')
     - If isAuthenticated && inAuthGroup → router.replace('/')
  4. Changed Stack to always render both (auth) and (tabs) routes
  5. Removed the conditional Stack.Screen rendering and key={authKey}
  
  Issue 2 (error handling):
  - Changed error extraction in login.tsx to handle nested error object structure
  - Now checks if errorData is string or object, extracts inner detail property
  - Code: `const errorMessage = typeof errorData === 'string' ? errorData : errorData?.detail || 'Login failed'`

verification: |
  Issue 1: VERIFIED by user - login page shows correctly for new users
  Issue 2: VERIFIED by user - error messages display correctly as text

files_changed: [frontend/app/_layout.tsx, frontend/app/(auth)/login.tsx]
