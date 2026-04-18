---
created: 2026-04-18T15:13:38.587Z
title: 设计setting页面和个人卡片UI
area: ui
files:
  - frontend/app/(tabs)/profile.tsx
  - frontend/src/api/capsules.ts
  - backend/app/api/v1/capsules.py
  - backend/app/models/user.py
---

## Problem

当前需要完善个人资料页面（Profile/Settings页面），展示用户的完整个人信息和胶囊活动统计。用户希望看到一个综合性的个人卡片，包含：

1. 基本信息：昵称、邮箱、手机号
2. 头像：需要检查数据库是否支持头像字段
3. 胶囊统计：总胶囊数、已解锁数等
4. 热门胶囊：点赞数最多的三个胶囊卡片

## Solution

实现步骤：

1. **数据库检查**：确认 User 模型是否已有 avatar 字段，如无需要添加
2. **API 端点**：确认或创建以下API
   - GET `/api/v1/users/me` - 获取当前用户完整信息
   - GET `/api/v1/capsules/stats` - 获取胶囊统计信息（可能已存在）
   - GET `/api/v1/capsules/top-liked?limit=3` - 获取用户点赞数最多的胶囊
3. **前端 UI 设计**：
   - 个人卡片组件，展示头像、昵称、email、phone
   - 统计信息区域：总胶囊数、已解锁数、待解锁数等
   - 热门胶囊卡片列表（使用现有 CapsuleCard 组件）
4. **集成到 Profile 页面**：将以上组件集成到 frontend/app/(tabs)/profile.tsx

需要考虑的头像实现方式：
- 如果数据库支持 avatar 字段，使用数据库存储头像URL
- 如果不支持，考虑使用 MinIO 存储头像文件
- 提供默认头像作为后备
