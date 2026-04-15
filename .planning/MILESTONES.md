# Milestones

## v1.5 Testing & Verification (In Progress: 2026-04-16)

**Goal:** 对v1.0已完成的所有功能进行全面的可行性测试，确保每个功能正常工作

**Test Coverage:**
- 后端API: 8个阶段，47个API端点
- 前端UI: 8个主要页面
- 总计55个测试用例

**Key Deliverables:**
- [x] 测试文档 (TESTING-v1.5.md)
- [ ] 执行所有55个测试用例
- [ ] 修复发现的bug
- [ ] 确保核心功能100%可用

**Focus:** 不引入新功能，仅验证现有功能正常工作

---

## v1.0 MVP (Shipped: 2026-04-15)

**Phases completed:** 12 phases, 43 plans, 85 tasks

**Key accomplishments:**

- FastAPI project scaffold with layered structure, pydantic-settings configuration, SQLAlchemy 2.0 async engine, and health check endpoints
- Docker Compose configuration for FastAPI + PostgreSQL+PostGIS + MinIO development environment with health checks and service dependencies
- SQLAlchemy ORM models for 7 core tables (users, capsules, media_refs, comments, likes, reports, device_tokens) with PostGIS spatial index and Alembic async migration configuration
- GitHub Actions CI workflow with automated tests, migrations, and code style checks (Black, Ruff, isort)
- 1. [Rule 2 - Missing Critical] Added placeholder email for phone-only users
- (None - Plan 02 executed as specified)
- (None - Plan 03 executed as specified)
- Created Wave 0 test stubs, capsule model extensions, and Pydantic schemas with cross-field validation for all Phase 3 requirements
- Full capsule CRUD endpoints with PostGIS coordinate extraction, ownership verification, status-based edit protection, and 20 test cases covering all ownership and status boundary conditions
- CapsuleView model for view tracking, statistics schemas, debounce service, and stats/like API endpoints with 9 passing unit tests
- Replace PostgreSQL-specific pg_insert with SQLite-compatible SELECT-INSERT-or-UPDATE upsert pattern in record_view()
- Fix Geometry object .split() error by using PostGIS ST_X/ST_Y functions for coordinate extraction, and correct location storage format
- Pagination validation via FastAPI Query validators and zero-value guard for decrement_likes service
- Fixed 3 UAT gaps: test fixture isolation via second_auth_client, ALREADY_DELETED 409 status, and nested error response format -- all 26 tests passing
- MinIO service with async presigned URL generation and Pydantic media schemas for client-side image upload flow
- Media CRUD API with presigned URL upload flow, MinIO verification, ownership guards, and visibility-based access control for capsule images
- Avatar presign/confirm API endpoints reusing capsule image presigned URL flow with avatars/{user_id}/ path prefix
- In-memory rate limiting for presigned URL endpoints and daily cleanup task for orphan media files
- 创建的文件:
- APScheduler per-minute cron job that queries expired time-triggered capsules, updates status to unlocked, and pushes notifications to creators and bookmarkers
- Status:
- Implemented backend map API with PostGIS spatial queries, bbox validation, and rate limiting for secure capsule discovery on the campus map.
- One-liner:
- One-liner:
- Phase:
- Bidirectional friendship model with full request lifecycle (send, accept, reject, remove) and 7-day expiration filter for pending requests.
- CommentSection:
- AdminLog model with 6 action types, database migration with performance indexes, and comprehensive admin API schemas for audit trail
- Found during:
- Metrics:
- Admin infrastructure with typed API client, Zustand state management, role-protected routes, and dashboard showing system statistics
- Objective:
- Objective:
- Objective:

---
