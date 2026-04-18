---
created: 2026-04-18T15:01:22.532Z
title: 完成胶囊详情页面
area: ui
files:
  - frontend/src/api/capsules.ts
  - backend/app/api/v1/capsules.py
---

## Problem

当前系统缺少胶囊详情页面，用户无法查看单个胶囊的完整信息。已有的胶囊卡片只能显示摘要信息，但用户需要查看完整的胶囊详情，包括：
- 胶囊标题和描述
- 打开时间设置
- 关联的媒体文件（图片、音频等）
- 标签信息
- 创建时间
- 解锁条件

这限制了用户管理自己胶囊的能力，也影响整体用户体验。

## Solution

需要实现胶囊详情页面：

1. **后端 API 确认** (backend/app/api/v1/capsules.py)
   - 确认 GET `/api/v1/capsules/{capsule_id}` 端点已实现
   - 返回完整的胶囊对象数据

2. **前端 API 客户端** (frontend/src/api/capsules.ts)
   - 添加 `getCapsuleDetail(capsuleId: string)` 函数
   - 调用 GET `/api/v1/capsules/{capsule_id}` 端点

3. **前端页面** (frontend/app/capsule/[id].tsx 或类似路径)
   - 创建胶囊详情页面组件
   - 使用 React Suspense 或 loading 状态处理数据加载
   - 显示完整的胶囊信息（标题、描述、打开时间、媒体、标签等）
   - 添加返回按钮或导航
   - 集成删除功能（删除 todo 已存在）
   - 添加编辑功能（可选后续实现）

4. **导航**
   - 从胶囊卡片跳转到详情页面
   - 使用 Next.js 动态路由 `[id]`

关键约束：
- 需要处理 API 错误情况（404, 403 等）
- 需要验证用户是否有权查看该胶囊
- 媒体文件需要正确展示（图片、音频播放器等）
