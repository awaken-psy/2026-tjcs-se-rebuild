---
status: awaiting_human_verify
trigger: "给登录功能添加足够的错误提示，涵盖三种登录方式（邮箱+密码/手机+密码/手机+验证码），参考注册页面的错误提示实现方式"
created: 2026-04-18T00:00:00.000Z
updated: 2026-04-18T00:00:03.000Z
---

## Current Focus
hypothesis: 登录页面缺少字段级别的错误提示机制和实时验证功能 - 已确认并修复
test: TypeScript 编译通过，需要验证功能正确性
expecting: 登录页面有完整的错误提示功能
next_action: 等待用户验证功能

## Symptoms
expected: 登录功能应该有完善的错误提示，包括：1) 字段级别的错误提示（每个字段下方显示具体错误） 2) 实时验证（输入时校验格式） 3) 发送验证码失败时显示在相应字段下方 4) 登录失败时显示具体错误原因 5) 成功时使用 Snackbar 提示
actual: 当前登录页面只有一个全局错误提示，没有字段级别的错误提示，没有实时验证，发送验证码错误处理不完善
errors: 无具体错误，但用户体验不好
reproduction: 打开登录页面，尝试输入无效格式、发送验证码失败、登录失败等操作，观察错误提示情况
started: 一直都是这样，登录功能刚开发完成时就是这样

## Eliminated

## Evidence
- timestamp: 2026-04-18T00:00:00.000Z
  checked: login.tsx vs register.tsx 代码对比
  found: |
    login.tsx 缺失的功能（register.tsx 已有）：
    1. 没有字段级别的 error state（只有全局 error，没有 inputError/passwordError/codeError）
    2. 没有实时验证函数（validateEmail, validatePhone 等）
    3. 没有 handleInputChange 等实时校验处理
    4. 没有 HelperText 在字段下方显示错误
    5. 没有 Snackbar 成功提示
    6. 没有 clearFieldErrors 函数
    7. 没有 countdown 倒计时功能
    8. 发送验证码错误只设置全局 error，不设置 phoneError
  implication: 需要参考 register.tsx 为 login.tsx 添加相同的错误提示机制

- timestamp: 2026-04-18T00:00:01.000Z
  checked: TypeScript 编译
  found: 修复后的 login.tsx 编译通过，无错误
  implication: 代码修复完成，可以进行功能验证

## Resolution
root_cause: login.tsx 缺少字段级别错误提示机制，只有一个全局 error state，没有实时验证，没有 Snackbar 成功提示
fix: 参考 register.tsx 为 login.tsx 添加了完整的错误提示功能：
  1. 添加字段级别的 error state（inputError, passwordError, codeError）
  2. 添加实时验证函数（validateInput, validatePassword, validateCode）
  3. 添加输入变化处理函数（handleInputChange, handlePasswordChange, handleCodeChange）
  4. 添加 HelperText 在每个字段下方显示错误
  5. 添加 Snackbar 成功提示
  6. 添加 clearFieldErrors 函数
  7. 添加 countdown 倒计时功能（60秒）
  8. 发送验证码错误显示在 inputError 字段下方
  9. 针对不同错误码（INVALID_CREDENTIALS, ACCOUNT_LOCKED, USER_NOT_FOUND, INVALID_SMS_CODE）显示友好提示
  10. 修复 TypeScript 类型问题（timerRef 类型、setUser 参数类型）
verification: TypeScript 编译通过
files_changed: [frontend/app/(auth)/login.tsx]
