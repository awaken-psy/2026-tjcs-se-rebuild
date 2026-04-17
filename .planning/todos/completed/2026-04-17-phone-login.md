---
created: 2026-04-17T19:25:24.300Z
title: 手机登录
area: auth
files:
  - frontend/src/api/auth.ts
  - backend/app/schemas/auth.py
---

## Problem

用户希望使用手机号进行登录。目前系统已支持手机号注册（通过短信验证码），但可能缺少手机号直接登录的功能。

## Solution

需要在认证模块中添加手机号登录功能。这可能包括：
- 短信验证码登录（无密码）
- 手机号+密码登录
