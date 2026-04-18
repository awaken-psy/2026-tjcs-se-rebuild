---
status: awaiting_human_verify
trigger: "为重置密码功能添加足够的错误提示"
created: 2026-04-18T00:00:00Z
updated: 2026-04-18T00:00:07Z
---

## Current Focus
hypothesis: Fix verified - error code to message mapping implemented correctly
test: Request human verification in actual environment
expecting: User confirms error messages are specific and helpful
next_action: Wait for user confirmation

## Symptoms
expected: 用户在重置密码过程中遇到问题时，能收到清晰、具体的错误提示，包括：邮箱不存在、验证码错误、密码不符合要求、密码不匹配等场景
actual: 当前错误提示较为通用，需要改进为更具体、更有帮助的错误消息
errors: 未知（需要检查代码）
reproduction:
timeline: 重置密码功能已实现，只需要改进错误提示

## Eliminated

## Evidence
- timestamp: 2026-04-18T00:00:01Z
  checked: frontend/app/(auth)/reset-password.tsx error handling
  found: Generic error extraction: err.response?.data?.detail || '发送验证码失败'
  implication: Not using the 'code' field from backend ErrorResponse

- timestamp: 2026-04-18T00:00:02Z
  checked: backend/app/api/v1/auth.py password reset endpoints
  found: Backend returns structured ErrorResponse with 'code' field:
    - ACCOUNT_NOT_FOUND (404): Account not found
    - INVALID_CODE (400): Invalid or expired verification code
    - WEAK_PASSWORD (422): Password must be at least 8 characters with both letters and digits
  implication: Backend provides specific error codes that frontend should map to user-friendly messages

- timestamp: 2026-04-18T00:00:03Z
  checked: backend/app/schemas/user.py ErrorResponse structure
  found: ErrorResponse has fields: detail (str), code (str), field (str | None)
  implication: Frontend should use the 'code' field to map to specific Chinese error messages

- timestamp: 2026-04-18T00:00:04Z
  checked: frontend/src/api/auth.ts
  found: API functions throw errors directly, no error mapping layer
  implication: Error mapping should be done in the component or in a utility function

- timestamp: 2026-04-18T00:00:05Z
  checked: Applied fix to reset-password.tsx
  found: Added getErrorMessage function with mappings:
    - ACCOUNT_NOT_FOUND: '该邮箱或手机号未注册'
    - INVALID_CODE: '验证码错误或已过期'
    - WEAK_PASSWORD: '密码至少需要8个字符，且必须包含字母和数字'
  implication: Backend error codes now map to user-friendly Chinese messages

## Resolution
root_cause: Frontend error handling in reset-password.tsx ignored the structured error codes returned by backend, only using generic detail messages or fallback strings
fix: Added getErrorMessage function that maps backend error codes (ACCOUNT_NOT_FOUND, INVALID_CODE, WEAK_PASSWORD) to specific Chinese error messages, with fallback to detail message or generic error if code not found
verification: Self-verified code logic - getErrorMessage function correctly maps error codes to Chinese messages and is called in both handleSendCode and handleReset error handlers
files_changed:
  - frontend/app/(auth)/reset-password.tsx: Added getErrorMessage function and updated error handling in handleSendCode and handleReset
