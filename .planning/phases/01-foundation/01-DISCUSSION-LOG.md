# Phase 1: Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-12
**Phase:** 01-foundation
**Areas discussed:** 项目结构, Docker配置, 数据库设计, CI/CD, 代码风格

---

## 项目结构

| Option | Description | Selected |
|--------|-------------|----------|
| 标准分层结构 | app/api/、app/models/、app/schemas/、app/services/ - 行业主流，清晰分层 | ✓ |
| 模块化结构 | 按功能模块划分，适合大型项目 | |
| 扁平结构 | 最小化结构，适合小项目 | |

**User's choice:** 标准分层结构（推荐）

---

## 配置管理

| Option | Description | Selected |
|--------|-------------|----------|
| 环境变量 + Pydantic | .env 文件 + pydantic-settings，主流做法，安全且灵活 | ✓ |
| YAML 配置文件 | 适合复杂配置场景 | |
| 纯环境变量 | 简单直接但不类型安全 | |

**User's choice:** 环境变量 + Pydantic（推荐）

---

## Docker 编排

| Option | Description | Selected |
|--------|-------------|----------|
| 完整开发栈 | FastAPI + PostgreSQL + MinIO 三个容器，完整模拟生产环境 | ✓ |
| 仅数据库容器 | PostgreSQL + PostGIS，FastAPI 本地运行 | |
| 单容器所有服务 | 不推荐但简单 | |

**User's choice:** 完整开发栈（推荐）

---

## 图片存储方案

| Option | Description | Selected |
|--------|-------------|----------|
| MinIO 本地存储 | S3 兼容，免费且模拟生产环境 | ✓ |
| 云存储 | 生产用云存储，开发环境跳过或用本地文件系统 | |
| 暂不决定 | Phase 4 再决定 | |

**User's choice:** MinIO 本地存储（推荐）

---

## 初始数据库 Schema 范围

| Option | Description | Selected |
|--------|-------------|----------|
| 完整核心 Schema | 创建全部核心表，后续阶段直接使用 | ✓ |
| 最小 Schema | 仅创建 users 表 | |
| 按阶段演进 | 每个阶段按需添加表 | |

**User's choice:** 完整核心 Schema（推荐）

---

## 地理空间索引

| Option | Description | Selected |
|--------|-------------|----------|
| 创建空间索引 | 为 location 字段创建 GiST 索引，性能优先 | ✓ |
| 延后创建 | Phase 5/6 实现解锁功能时再创建 | |

**User's choice:** 创建空间索引（推荐）

---

## 数据库迁移工具

| Option | Description | Selected |
|--------|-------------|----------|
| Alembic | FastAPI 主流迁移工具，自动生成迁移脚本 | ✓ |
| 手动 SQLAlchemy | 使用 Metadata.create_all() | |

**User's choice:** Alembic（推荐）

---

## CI/CD 配置

| Option | Description | Selected |
|--------|-------------|----------|
| GitHub Actions | 免费额度足够，自动化测试和代码检查 | ✓ |
| 暂不配置 | 基础阶段先不配置 | |

**User's choice:** GitHub Actions（推荐）

**Note:** 用户询问 GitHub Actions 是否需要 Pro 账户。回答：不需要，公共仓库完全免费，私有仓库每月 2000 分钟免费额度。

---

## Python 代码风格工具

| Option | Description | Selected |
|--------|-------------|----------|
| Black + Ruff | 自动格式化和代码检查 | ✓ |
| Flake8 + pylint | 传统工具链 | |
| 暂不配置 | 基础阶段不配置 | |

**User's choice:** Black + Ruff（推荐）

---

## 管理后台框架

| Option | Description | Selected |
|--------|-------------|----------|
| 不包含 | Phase 8 前不需要，减少工作量 | ✓ |
| 包含基础框架 | 现在 admin 路由和模板 | |

**User's choice:** 不包含（推荐）

---

## Claude's Discretion

- 数据库表具体字段定义
- Docker Compose 具体配置参数
- GitHub Actions workflow 具体步骤
- FastAPI 项目初始化细节

## Deferred Ideas

- 管理后台框架 → Phase 8
