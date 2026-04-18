---
status: awaiting_human_verify
trigger: "Investigate issue: android-login-axios-error - Android app login requests fail with AxiosError, but backend shows no error response"
created: 2026-04-18T01:52:26Z
updated: 2026-04-18T02:15:00Z
---

## Current Focus
hypothesis: Network connectivity issue resolved. Now investigating why error message isn't displaying properly despite backend sending correct error data. Added debug logging to login form to capture full error structure when catch block runs.
test: Request user to restart Expo dev server, attempt login again, and share the console log output showing the full error structure
expecting: Console.log will reveal whether err.response?.data exists and contains code/detail, or if the error structure is different than expected
next_action: Wait for user to provide console output showing error structure

## Symptoms
expected: 登录成功发送到后端并返回响应
actual: 后端没有错误码，只看到通用的 AxiosError
errors: AxiosError from axios library, no specific error message visible in stack trace
reproduction: User attempting to login from Android app with phone "17676523302" and password "wwww2222"
timeline: 之前可以正常登录，现在出问题了

**Stack trace analysis:**
- AxiosError constructor triggered
- Error originates from axios error handling
- XMLHttpRequest completed with error state
- Error logged through Logger.apiError in src/api/client.ts
- Request was attempting POST /auth/login

## Eliminated
- hypothesis: Backend service is down or not responding
  evidence: Docker logs show backend is healthy and running on port 8000, health checks are successful
  timestamp: 2026-04-18T01:57:00Z
- hypothesis: Backend CORS or authentication configuration issue
  evidence: Backend logs show no incoming login requests at all, indicating requests never reach the backend
  timestamp: 2026-04-18T01:57:00Z
- hypothesis: Android app code bug or API request formatting issue
  evidence: Frontend logs show request is being properly formatted and sent, but fails at network level
  timestamp: 2026-04-18T01:52:26Z

## Evidence
- timestamp: 2026-04-18T01:52:26Z
  checked: Initial symptom analysis
  found: Request logged but axios error occurs, no backend error response visible
  implication: Request may not be reaching backend or failing before backend processes it
- timestamp: 2026-04-18T01:57:00Z
  checked: Docker container status and backend logs
  found: Backend is healthy and running, but only health check requests visible (no /auth/login requests)
  implication: Android app requests are not reaching the backend service
- timestamp: 2026-04-18T01:57:30Z
  checked: Network configuration and IP addresses
  found: .env file contains stale IP (100.80.96.80), actual WLAN IP is 100.78.158.71
  implication: IP address mismatch causes network connectivity failure - requests go to unreachable address
- timestamp: 2026-04-18T01:58:00Z
  checked: Backend accessibility testing with curl
  found: Current IP (100.78.158.71:8000) responds successfully with {"status":"ok","database":"connected"}, old IP (100.80.96.80:8000) times out after 5 seconds
  implication: Confirmed root cause - stale IP address in .env file causes network connectivity failure
- timestamp: 2026-04-18T02:03:16Z
  checked: Post-fix behavior from user
  found: Backend now receives login requests and logs "401 Unauthorized", APIClient logs warning "401 Unauthorized - tokens cleared and auth state updated", but UI shows generic AxiosError instead of specific error message
  implication: Network connectivity issue resolved. New problem: Error handling chain is broken - backend returns proper error data (code: "INVALID_CREDENTIALS", detail: "Invalid credentials"), but UI doesn't display it
- timestamp: 2026-04-18T02:10:00Z
  checked: frontend/src/api/client.ts response interceptor
  found: On 401 error, interceptor logs warning, clears tokens, then returns Promise.reject(error) - passes original axios error unchanged
  implication: Error data from backend IS present in error.response.data, but interceptor doesn't modify it before passing to caller
- timestamp: 2026-04-18T02:10:00Z
  checked: frontend/app/(auth)/login.tsx error handling (lines 174-195)
  found: Login form properly extracts errorCode from err.response?.data?.code and errorData from err.response?.data?.detail, handles INVALID_CREDENTIALS code with specific message
  implication: Error handling code IS correct and should display proper error message
- timestamp: 2026-04-18T02:10:00Z
  checked: backend/app/api/v1/auth.py (lines 272-278)
  found: Backend returns HTTPException(401) with ErrorResponse containing code="INVALID_CREDENTIALS" and detail="Invalid credentials"
  implication: Backend IS sending proper error data structure
- timestamp: 2026-04-18T02:15:00Z
  checked: Error handling logic in login form vs axios error structure
  found: Need to see actual error structure when catch block runs. Added console.log to capture: err?.message, err?.response, err?.response?.data, err?.response?.status, err?.code
  implication: Will reveal if err.response?.data is undefined (causing fallback to generic message) or if error structure is different than expected

## Resolution
root_cause: PARTIALLY RESOLVED - Network connectivity issue was stale IP address (100.80.96.80 vs 100.78.158.71). After fix, requests now reach backend but error display issue remains: 401 response with proper error data is not being displayed to user. Root cause of error display issue UNKNOWN pending debug output.
fix: Updated EXPO_PUBLIC_API_URL in frontend/.env file from http://100.80.96.80:8000/api/v1 to http://100.78.158.71:8000/api/v1. Added debug logging to login form to capture full error structure.
verification: Network connectivity verified - backend now receives requests. Error display verification pending user feedback on console output.
files_changed: [frontend/.env, frontend/app/(auth)/login.tsx]
