# Phase 1: Foundation - Context

**Gathered:** 2026-04-12
**Status:** Ready for planning

<domain>
## Phase Boundary

建立项目脚手架、数据库、Docker、迁移和 CI —— 这是基础设施阶段。开发者可以通过 `docker compose up` 启动完整开发环境，数据库 schema 已就绪，迁移系统可用，CI 流程配置完成。

**不包含：** 用户功能、业务逻辑、管理后台框架

</domain>

<decisions>
## Implementation Decisions

### 项目结构
- **D-01:** 采用标准分层结构 (`app/api/`, `app/models/`, `app/schemas/`, `app/services/`) — 行业主流，清晰分层
- **D-02:** 配置管理使用环境变量 + Pydantic-settings (`.env` 文件) — 安全且灵活

### Docker 编排
- **D-03:** Docker Compose 包含完整开发栈：FastAPI + PostgreSQL (PostGIS) + MinIO — 完整模拟生产环境
- **D-04:** 图片存储使用 MinIO 本地存储 — S3 兼容，免费且便于开发测试

### 数据库设计
- **D-05:** 初始 Schema 包含完整核心表：`users`, `capsules`, `media_refs`, `comments`, `likes`, `reports`, `device_tokens` — 后续阶段直接使用
- **D-06:** 为 `capsules.location` 字段创建 PostGIS GiST 空间索引 — 性能优先
- **D-07:** 使用 Alembic 作为数据库迁移工具 — 自动生成迁移脚本，成熟稳定

### 开发工具
- **D-08:** 配置 GitHub Actions CI/CD — 自动运行测试和代码检查
- **D-09:** Python 代码风格工具：Black + Ruff + isort — 自动格式化和代码检查

### Claude's Discretion
- 数据库表具体字段定义（参照 ROADMAP Success Criteria 第 3 点）
- Docker Compose 具体配置参数
- GitHub Actions workflow 具体步骤
- FastAPI 项目初始化细节

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### 项目规范
- `.planning/PROJECT.md` — 项目愿景、技术栈、约束条件
- `.planning/REQUIREMENTS.md` — 需求列表，追踪到各阶段
- `.planning/ROADMAP.md` — Phase 1 Success Criteria 定义

### 外部参考
- SRS 文档：`G10-码到成功队-时光胶囊-SRS.md` — 原始需求规格，可参考但不完全遵守

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
无 — 项目为空目录

### Established Patterns
无 — 这是第一个阶段

### Integration Points
无 — 从零开始

</code_context>

<specifics>
## Specific Ideas

无特殊要求 — 采用标准 FastAPI 项目结构即可

</specifics>

<deferred>
## Deferred Ideas

- **管理后台框架** — 延后至 Phase 8 实现

</deferred>

---

*Phase: 01-foundation*
*Context gathered: 2026-04-12*
