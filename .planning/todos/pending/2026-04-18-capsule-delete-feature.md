---
created: 2026-04-18T14:42:39.671Z
title: 胶囊删除功能
area: api
files:
  - backend/app/api/v1/capsules.py
  - frontend/src/api/capsules.ts
---

## Problem

当前系统缺少胶囊删除功能，用户无法删除自己创建的胶囊。这在以下场景中会成为问题：
- 用户误创建了错误的胶囊
- 用户想要清理过时或不需要的胶囊
- 测试阶段需要删除测试数据

缺少删除功能会导致数据积累和用户体验问题。

## Solution

需要实现胶囊删除功能：

1. **后端 API (backend/app/api/v1/capsules.py)**
   - 添加 DELETE `/api/v1/capsules/{capsule_id}` 端点
   - 验证请求者是胶囊创建者
   - 删除胶囊记录及相关联的媒体文件
   - 返回适当的响应和错误处理

2. **前端 API 客户端 (frontend/src/api/capsules.ts)**
   - 添加 `deleteCapsule(capsuleId: string)` 函数

3. **前端 UI**（后续实现）
   - 在胶囊详情页添加删除按钮
   - 添加确认对话框防止误删
   - 处理删除成功/失败的状态

关键约束：
- 只有胶囊创建者才能删除
- 删除操作应该是不可逆的（或需要二次确认）
- 需要清理关联的媒体文件以节省存储空间
