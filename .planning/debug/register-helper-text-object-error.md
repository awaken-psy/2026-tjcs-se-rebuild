---
status: resolved
trigger: "register-helper-text-object-error"
created: 2026-04-15T08:00:00Z
updated: 2026-04-15T08:05:00Z
resolved: 2026-04-15T08:05:00Z
---

## Current Focus
hypothesis: CONFIRMED - Pydantic validation errors are objects, not strings
test: fix error handling in register.tsx
expecting: error messages display correctly as strings
next_action: apply fix

## Symptoms
expected: 注册失败时显示错误信息字符串
actual: 报错 "Objects are not valid as a React child (found: object with keys {type, loc, msg, input, ctx})"
errors: React Native render error in HelperText component
reproduction: 1. 打开注册页面 2. 输入不符合要求的密码（如太短） 3. 点击注册按钮
started: 从注册功能实现后

## Root Cause Analysis

### Evidence Chain
1. **Error message pattern**: `{type, loc, msg, input, ctx}` is Pydantic validation error format
2. **Frontend code** (`register.tsx:24`):
   ```typescript
   setError(err.response?.data?.detail || 'Registration failed');
   ```
3. **Backend returns**:
   - Custom errors: `ErrorResponse(detail: string, code: string)` - returns string
   - Pydantic validation errors: Array of `[{type, loc, msg, input, ctx}]` - returns objects

### Root Cause
When password validation fails (e.g., < 8 characters), FastAPI returns Pydantic validation error as array of objects. Frontend assigns this array to `error` state, which is then rendered by `<HelperText>` causing React to throw "Objects are not valid as a React child".

## Fix Strategy
Handle both error formats:
1. If `detail` is string: use directly
2. If `detail` is array (Pydantic errors): extract first error message
3. Fallback to generic message

## Eliminated
None yet

## Evidence
- timestamp: 2026-04-15T08:00:00Z
  checked: register.tsx error handling
  found: Direct assignment of potentially object data to string state
  implication: Need to normalize error message format
