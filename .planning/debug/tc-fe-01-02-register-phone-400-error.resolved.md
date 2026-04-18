---
status: resolved
trigger: "tc-fe-01-02-register-phone-400-error: 手机注册时 POST /api/v1/auth/register/phone 返回错误"
created: 2026-04-17T06:35:26Z
updated: 2026-04-17T23:35:00Z
resolved: 2026-04-17T23:35:00Z
---

## Current Focus
**RESOLVED** - All issues have been fixed.

## Symptoms
expected: 注册成功，用户创建完成，跳转到主页
actual: 注册时报 AxiosError，但数据库中用户已创建
errors:
- 初始问题: 验证码不匹配导致 400 Bad Request
- 第一次修复后: 500 Internal Server Error - AuthResponse 验证失败
- 第二次修复后: 500 Internal Server Error - UserPrivate 验证失败
reproduction:
1. 打开手机注册页面
2. 输入手机号：17676523302
3. 点击获取验证码
4. 输入收到的验证码
5. 输入显示名称和密码
6. 点击注册按钮
timeline:
- 2026-04-17 06:35:26: 初始问题发生
- 2026-04-17 23:08:54: 发现 AuthResponse 验证错误
- 2026-04-17 23:16:30: 发现 UserPrivate 验证错误
- 2026-04-17 23:35:00: 所有问题已修复

## Root Causes Found

### Issue 1: 验证码不匹配
root_cause: AlibabaCloudPnsService.generate_verification_code() 方法生成随机验证码并存储在内存中，但调用阿里云 API 时使用 template_param='{"code":"##code##","min":"4"}'，这告诉阿里云生成它自己的验证码。用户收到阿里云生成的验证码，但后端验证的是本地生成的验证码，导致验证永远失败。

fix: 将 template_param 改为使用本地生成的验证码值：f'{{"code":"{code}","min":"4"}}'

files_changed: ["backend/app/services/sms.py"]

### Issue 2: AuthResponse email 验证错误
root_cause: AuthResponse schema 的 email 字段定义为必需的 str 类型，但手机注册的用户 email 为 None，导致 Pydantic 验证失败，返回 500 Internal Server Error。

fix: 将 AuthResponse.email 字段改为可选：email: str | None = None

files_changed: ["backend/app/schemas/auth.py"]

### Issue 3: UserPrivate/UserResponse email 验证错误
root_cause: UserPrivate 和 UserResponse schema 的 email 字段都定义为必需的 str 类型。当注册成功后调用 GET /users/me 时，后端尝试将手机注册用户（email 为 None）序列化为这些 schema，导致 Pydantic 验证失败。

fix: 将 UserPrivate.email 和 UserResponse.email 字段都改为可选：email: str | None = None

files_changed: ["backend/app/schemas/user.py"]

## Additional Improvements

### 前端错误提示优化
为注册和登录页面添加了友好的中文错误提示：

**注册页面 (register.tsx):**
- PHONE_EXISTS → "该手机号已注册，请直接登录"
- EMAIL_EXISTS → "该邮箱已注册，请直接登录"
- INVALID_SMS_CODE → "验证码无效或已过期"
- INVALID_EMAIL_CODE → "验证码无效或已过期"
- WEAK_PASSWORD → "密码强度不足，至少需要8个字符且包含字母和数字"

**登录页面 (login.tsx):**
- INVALID_CREDENTIALS → "邮箱或手机号与密码不匹配" / "手机号或验证码不正确"
- ACCOUNT_LOCKED → "账号已被锁定，请稍后再试或联系客服"
- INVALID_SMS_CODE → "验证码无效或已过期"

files_changed: ["frontend/app/(auth)/register.tsx", "frontend/app/(auth)/login.tsx"]

## Resolution
all_issues_resolved: true
resolution_summary: 修复了手机注册流程中的三个关键问题：1) 验证码生成和发送不一致；2) 多个 Pydantic schema 的 email 字段不支持 None 值。同时优化了前后端的错误提示，提升用户体验。

resolution_applied: 2026-04-17T23:35:00Z
