# Phase 4: Media Upload - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-14
**Phase:** 04-media-upload
**Areas discussed:** Presigned URL 流程, 图片与胶囊关联, 图片访问控制, 头像上传流程, 图片管理（删除/替换/排序）, 错误处理与重试, 上传体验优化, API 限流, 孤儿图片清理

---

## Presigned URL 流程

| Option | Description | Selected |
|--------|-------------|----------|
| 两步流程（获取→上传→确认） | 后端不验证文件存在，信任客户端确认 | |
| 简化流程（获取→上传，无需确认） | 依赖 MinIO 事件通知确认上传，需额外基础设施 | |
| 带验证流程（获取→上传→验证确认） | 确认时后端用 stat_object 验证文件存在 | ✓ |

**User's choice:** 带验证流程（获取→上传→验证确认）
**Notes:** 用户在了解 presigned URL 概念后选择了方案 C

---

## 图片与胶囊关联

| Option | Description | Selected |
|--------|-------------|----------|
| 图片必须关联已有胶囊 | 用户创建胶囊（草稿）后才能上传图片 | ✓ |
| 图片先独立存在，后绑定 | 支持先传图再写内容 | |
| 前端本地缓存，发布时一起上传 | 后端不处理草稿图片 | |

| Option | Description | Selected |
|--------|-------------|----------|
| 胶囊删除 → 图片同步删除 | cascade 级联删除，无孤儿文件 | ✓ |
| 图片与胶囊同步软删除 | 保留 30 天支持恢复 | |
| 图片独立生命周期 | 依靠 MinIO 生命周期策略清理 | |

**User's choice:** 图片必须关联已有胶囊，删除时同步删除

---

## 图片访问控制

| Option | Description | Selected |
|--------|-------------|----------|
| 公开 URL（依赖链接保密性） | 固定 URL，任何人拿到就能访问 | |
| 后端代理访问（每次验证权限） | 后端转发图片，安全性最高但压力大 | |
| Presigned GET URL（按需生成临时链接） | 后端验证权限后生成临时 URL，5 分钟有效 | ✓ |

**User's choice:** Presigned GET URL（按需生成临时访问链接）
**Notes:** 用户在了解三种访问控制方式后选择了 presigned GET URL 方案

---

## 头像上传流程

| Option | Description | Selected |
|--------|-------------|----------|
| 复用同一套流程，路径区分 | 同一 bucket，avatars/ vs capsules/ 前缀 | ✓ |
| 单独 bucket，独立流程 | 独立 bucket 完全隔离 | |

| Option | Description | Selected |
|--------|-------------|----------|
| 与胶囊图片相同限制（5MB） | 统一限制，简单一致 | ✓ |
| 更小限制（2MB）+ 固定尺寸 | 头像不需要高清 | |

**User's choice:** 复用同一套 presigned URL 流程，通过路径前缀区分；大小限制与胶囊图片相同（5MB）

---

## Claude's Discretion

- presigned PUT URL 有效期：10 分钟
- presigned GET URL 有效期：5 分钟
- 图片数量限制由前端校验（最多 9 张），后端可选校验
- 内容类型白名单：image/jpeg, image/png

---

## 图片管理（删除/替换/排序）

| Option | Description | Selected |
|--------|-------------|----------|
| 立即删除（MinIO + 数据库） | 删除 API，从 MinIO 删除文件 + 删除 MediaRef 记录 | ✓ |
| 软删除（与胶囊同步） | 标记 deleted，定时清理，支持撤销 | |

| Option | Description | Selected |
|--------|-------------|----------|
| 删除+重新上传 | 用户删除旧图 + 重新上传新图，两步操作 | ✓ |
| 专用替换 API | 一步完成删除旧图并上传新图 | |

| Option | Description | Selected |
|--------|-------------|----------|
| 前端拖拽 + 后端 reorder 批量更新 | 按上传时间排序，前端拖拽后调用 reorder API 更新 order 字段 | ✓ |
| 上传时确定顺序，后续不可调 | 上传时指定 order，之后固定不变 | |

**User's choice:** 立即删除、替换=删除+重传、前端拖拽排序+后端 reorder API

---

## 错误处理与重试

| Option | Description | Selected |
|--------|-------------|----------|
| 客户端重新获取 URL 重试 | 失败后重新调用 presign API 获取新 URL，全新流程 | ✓ |
| 复用同一 URL 重试 | 用同一个 URL 重试，可能用过期 URL | |

| Option | Description | Selected |
|--------|-------------|----------|
| 重新获取 URL（自动） | URL 过期后客户端自动重新获取新 URL | ✓ |
| 后台清理 + 用户提示 | 定时清理未确认记录，提示用户重新上传 | |

**User's choice:** 失败后重新获取 URL 重试，过期自动重新获取

---

## 上传体验优化

| Option | Description | Selected |
|--------|-------------|----------|
| 串行上传（一张一张传） | 一张完成后再传下一张，简单可靠，进度清晰 | ✓ |
| 并行上传（同时传多张） | 同时上传多张，更快但复杂度高 | |
| 并行 + 限流（最多 3 并发） | 折中方案 | |

| Option | Description | Selected |
|--------|-------------|----------|
| 前端取消请求 | 取消 HTTP 请求，未确认图片定时清理 | ✓ |
| 专用取消 API | 后端主动清理未完成的上传记录 | |

**User's choice:** 串行上传、前端取消请求

---

## API 限流

| Option | Description | Selected |
|--------|-------------|----------|
| 按用户限流（20次/分钟） | 每用户每分钟最多 20 个 presigned URL，超出 429 | ✓ |
| 不限流，依赖存储容量 | 不对 presign API 限流，依赖 MinIO 容量限制 | |

**User's choice:** 按用户限流 20次/分钟

---

## 孤儿图片清理

| Option | Description | Selected |
|--------|-------------|----------|
| 定时清理过期草稿 + 图片（30天） | 定时任务每天检查草稿创建时间，超30天未发布的草稿及图片一并删除 | ✓ |
| 不清理，依赖用户手动管理 | 不清理孤儿图片，依赖存储容量和用户手动删除 | |
| 前端主动清理（离开页面时提示） | 前端检测用户离开草稿页面时提示保存或放弃 | |

**User's choice:** 定时清理过期草稿 + 图片（30天）
**Notes:** Claude 识别了这个边缘场景——用户上传图片到草稿后放弃，导致 MinIO 中积累孤儿文件

---

## Deferred Ideas

None — discussion stayed within phase scope
