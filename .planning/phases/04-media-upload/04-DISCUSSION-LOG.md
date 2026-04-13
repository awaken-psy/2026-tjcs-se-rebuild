# Phase 4: Media Upload - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-14
**Phase:** 04-media-upload
**Areas discussed:** Presigned URL 流程, 图片与胶囊关联, 图片访问控制, 头像上传流程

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

## Deferred Ideas

None — discussion stayed within phase scope
