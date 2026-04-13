# Phase 4: Media Upload - Context

**Gathered:** 2026-04-14
**Status:** Ready for planning

<domain>
## Phase Boundary

用户可以通过 presigned URL 流程上传图片（胶囊附件和头像）。包含：
- 胶囊图片上传（最多 9 张 JPEG/PNG，每张最大 5MB）
- 头像上传（复用同一流程）
- 图片存储到 MinIO
- 图片访问控制（presigned GET URL）

**不包含：** 图片压缩处理（客户端完成）、CDN 分发、视频支持、图片水印

</domain>

<decisions>
## Implementation Decisions

### Presigned URL 流程
- **D-01:** 采用带验证的三步流程：获取 presigned URL → 客户端直接上传到 MinIO → 确认时后端验证文件存在
- **D-02:** 后端使用 MinIO `stat_object` 验证文件存在、大小、类型，验证通过后才创建 MediaRef 记录
- **D-03:** 后端永远不接收图片字节，只负责生成 URL 和验证

### 图片与胶囊关联
- **D-04:** 图片必须关联已有胶囊（capsule_id 必填），不支持独立上传后再绑定
- **D-05:** 用户创建胶囊（草稿）后才能上传图片
- **D-06:** 胶囊删除时，MinIO 中的图片文件同步删除（级联删除）
- **D-07:** MediaRef 表已有 `capsule_id` 外键 + `ondelete="CASCADE"`，数据库层面已支持级联

### 图片访问控制
- **D-08:** 使用 presigned GET URL 实现图片访问控制
- **D-09:** 客户端请求图片时，后端验证用户权限后生成临时访问链接（有效期 5 分钟）
- **D-10:** 公开胶囊：任何登录用户可获取图片 URL
- **D-11:** 私有胶囊：仅创建者可获取图片 URL
- **D-12:** 好友可见胶囊：创建者的好友可获取图片 URL

### 头像上传流程
- **D-13:** 头像与胶囊图片复用同一套 presigned URL 流程
- **D-14:** 通过路径前缀区分：`avatars/{user_id}/` vs `capsules/{capsule_id}/`
- **D-15:** 头像文件大小限制与胶囊图片相同（5MB）
- **D-16:** 头像上传后更新 User.avatar_url 字段

### Claude's Discretion
- presigned PUT URL 有效期：10 分钟（上传需要时间）
- presigned GET URL 有效期：5 分钟（足够显示图片）
- 图片数量限制由前端校验（最多 9 张），后端可选校验
- 内容类型白名单：image/jpeg, image/png

### 图片管理
- **D-17:** 用户删除图片时，立即从 MinIO 删除文件 + 删除 MediaRef 记录（级联删除）
- **D-18:** 用户替换图片 = 删除旧图 + 重新上传新图（两步操作）
- **D-19:** 图片显示顺序由 `order` 字段控制，用户在前端拖拽排序后调用 reorder API 批量更新
- **D-20:** reorder API 接收 `{media_ids: [3, 1, 2]}` 格式，批量设置 order 值

### 错误处理与重试
- **D-21:** 上传失败后，客户端重新调用 presign API 获取新 URL 后重试（全新流程）
- **D-22:** presigned URL 过期（10分钟）后，客户端自动重新获取新 URL
- **D-23:** 验证失败时（文件不存在/类型不符/大小超限），后端返回错误，客户端重新上传

### 上传体验
- **D-24:** 多张图片采用串行上传（一张完成后再传下一张），简单可靠
- **D-25:** 用户取消上传 = 前端取消 HTTP 请求，后端无需处理；未确认的图片由定时任务清理

### API 限流
- **D-26:** presigned URL 生成 API 按用户限流：20次/分钟，超出返回 429 Too Many Requests

### 孤儿图片清理
- **D-27:** 定时任务每天检查草稿胶囊的创建时间，超过 30 天未发布的草稿及其图片一并删除
- **D-28:** 清理任务同时删除 MinIO 中的文件和数据库中的 MediaRef 记录

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表，CAPS-02 映射到此阶段
- `.planning/ROADMAP.md` — Phase 4 Success Criteria 定义

### 先前阶段上下文
- `.planning/phases/03-capsule-core/03-CONTEXT.md` — 胶囊核心模型，MediaRef 已定义
- `.planning/phases/02-auth-identity/02-CONTEXT.md` — 认证与权限，D-13 头像延后至此

### 代码参考
- `backend/app/models/media_ref.py` — MediaRef 模型定义
- `backend/app/models/user.py` — User.avatar_url 字段
- `backend/app/config.py` — MinIO 配置（endpoint, access_key, secret_key, bucket）

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/models/media_ref.py` — MediaRef 模型已定义，包含 capsule_id, object_key, content_type, size, order
- `backend/app/config.py` — MinIO 配置已就绪（MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY, MINIO_BUCKET, MINIO_SECURE）
- `docker-compose.yml` — MinIO 服务已配置（端口 9000 API，9001 控制台）
- `backend/app/api/deps/auth.py` — get_current_user 依赖，用于权限验证

### Established Patterns
- 分层架构：`app/api/`（路由）、`app/models/`（数据模型）、`app/schemas/`（Pydantic 模型）、`app/services/`（业务逻辑）
- 异步数据库操作：AsyncSession + await
- 认证保护路由：使用 `Depends(get_current_user)` 装饰器
- 错误响应：统一格式 `{detail, code, field?}` (Phase 2, D-17)

### Integration Points
- 媒体 API 将挂载 `app/api/v1/media/`（新建）
- 需要 minio Python 客户端库（`pip install minio`）
- MediaRef.capsule_id 已有 `ondelete="CASCADE"`，删除胶囊时级联删除记录

</code_context>

<specifics>
## Specific Ideas

- Presigned URL 流程让后端保持轻量，不处理文件字节
- 带验证的确认机制确保数据一致性，方便调试
- 图片访问控制保证私有胶囊的图片真正"私有"

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-media-upload*
*Context gathered: 2026-04-14*
