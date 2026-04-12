# Phase 1: Foundation - Research

**Researched:** 2026-04-12
**Domain:** FastAPI 项目脚手架、Docker 编排、PostgreSQL+PostGIS 数据库、Alembic 迁移、CI/CD
**Confidence:** HIGH

## Summary

Phase 1 建立完整的项目基础设施：FastAPI 后端脚手架、Docker Compose 开发环境（FastAPI + PostgreSQL + PostGIS + MinIO）、数据库迁移系统（Alembic）、初始 Schema 定义、以及 GitHub Actions CI/CD 流水线。所有技术选型已在 CONTEXT.md 中锁定，研究聚焦于具体实现细节和最佳实践。

**Primary recommendation:** 使用 SQLAlchemy 2.0 async 模式 + asyncpg 驱动连接 PostGIS，通过 GeoAlchemy2 处理空间数据类型；Docker Compose 使用官方镜像 `postgis/postgis:15-3.4-alpine` 和 `minio/minio:latest`；Alembic 配置需要自定义 `env.py` 以支持异步迁移。

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**项目结构**
- **D-01:** 采用标准分层结构 (`app/api/`, `app/models/`, `app/schemas/`, `app/services/`) — 行业主流，清晰分层
- **D-02:** 配置管理使用环境变量 + Pydantic-settings (`.env` 文件) — 安全且灵活

**Docker 编排**
- **D-03:** Docker Compose 包含完整开发栈：FastAPI + PostgreSQL (PostGIS) + MinIO — 完整模拟生产环境
- **D-04:** 图片存储使用 MinIO 本地存储 — S3 兼容，免费且便于开发测试

**数据库设计**
- **D-05:** 初始 Schema 包含完整核心表：`users`, `capsules`, `media_refs`, `comments`, `likes`, `reports`, `device_tokens` — 后续阶段直接使用
- **D-06:** 为 `capsules.location` 字段创建 PostGIS GiST 空间索引 — 性能优先
- **D-07:** 使用 Alembic 作为数据库迁移工具 — 自动生成迁移脚本，成熟稳定

**开发工具**
- **D-08:** 配置 GitHub Actions CI/CD — 自动运行测试和代码检查
- **D-09:** Python 代码风格工具：Black + Ruff + isort — 自动格式化和代码检查

### Claude's Discretion
- 数据库表具体字段定义（参照 ROADMAP Success Criteria 第 3 点）
- Docker Compose 具体配置参数
- GitHub Actions workflow 具体步骤
- FastAPI 项目初始化细节

### Deferred Ideas (OUT OF SCOPE)
- **管理后台框架** — 延后至 Phase 8 实现
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INFRA-01 | Docker Compose 启动 FastAPI + PostgreSQL+PostGIS + MinIO | Standard Stack: Docker Compose v5.0+, postgis/postgis:15-3.4-alpine, minio/minio:latest |
| INFRA-02 | Alembic 创建和应用异步迁移 | Architecture Patterns: Alembic async config, SQLAlchemy 2.0 async engine |
| INFRA-03 | 初始 Schema 包含 7 张核心表 + 空间索引 | Code Examples: GeoAlchemy2 geometry types, GiST index |
| INFRA-04 | FastAPI Swagger 文档 + 异步数据库连接 | Standard Stack: FastAPI 0.135+, asyncpg 0.31+ |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.135.3 [VERIFIED: PyPI 2026-04-01] | Web 框架 | 自动生成 OpenAPI 文档，高性能异步，类型安全 |
| SQLAlchemy | 2.0.49 [VERIFIED: PyPI 2026-04-03] | ORM | 2.0 版本原生支持 async，与 FastAPI 完美配合 |
| asyncpg | 0.31.0 [VERIFIED: PyPI 2025-11-24] | PostgreSQL 异步驱动 | FastAPI 官方推荐，性能最优 |
| Alembic | 1.18.4 [VERIFIED: PyPI 2026-02-10] | 数据库迁移 | SQLAlchemy 官方迁移工具，支持自动生成 |
| pydantic | 2.12.5 [VERIFIED: PyPI 2025-11-26] | 数据验证 | FastAPI 内置依赖，v2 性能大幅提升 |
| pydantic-settings | 2.13.1 [VERIFIED: PyPI 2026-02-19] | 配置管理 | 环境变量注入，与 Pydantic 无缝集成 |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| uvicorn | 0.44.0 [VERIFIED: PyPI 2026-04-06] | ASGI 服务器 | 开发和生产环境 |
| GeoAlchemy2 | 0.18.4 [VERIFIED: PyPI 2026-03-02] | PostGIS 空间类型 | 处理 geometry/geography 字段 |
| minio | 7.2.20 [VERIFIED: PyPI 2025-11-27] | MinIO Python SDK | S3 兼容对象存储操作 |
| python-multipart | 0.0.26 [VERIFIED: PyPI 2026-04-10] | 表单解析 | 文件上传支持 |
| python-dotenv | 1.2.2 [VERIFIED: PyPI 2026-03-01] | .env 文件加载 | 开发环境配置 |

### Development
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.0.3 [VERIFIED: PyPI 2026-04-07] | 测试框架 | 单元测试、集成测试 |
| pytest-asyncio | 1.3.0 [VERIFIED: PyPI 2025-11-10] | 异步测试支持 | 测试 async 函数 |
| httpx | 0.28.1 [VERIFIED: PyPI 2024-12-06] | HTTP 客户端 | FastAPI TestClient 底层 |
| black | 26.3.1 [VERIFIED: PyPI 2026-03-12] | 代码格式化 | 提交前自动格式化 |
| ruff | 0.15.10 [VERIFIED: PyPI 2026-04-09] | Linter | 替代 flake8/pylint，极速 |
| isort | 8.0.1 [VERIFIED: PyPI 2026-02-28] | import 排序 | 与 black 配合使用 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| asyncpg | psycopg3 (async) | asyncpg 性能更优，社区使用更广泛 [ASSUMED] |
| Alembic | SQLAlchemy-Migrate | Alembic 是官方工具，维护活跃，文档完善 |
| MinIO | Local filesystem | MinIO 提供 S3 兼容接口，便于后续迁移到云存储 |

**Installation:**
```bash
# Core dependencies
pip install fastapi uvicorn sqlalchemy asyncpg alembic pydantic pydantic-settings

# Spatial and storage
pip install geoalchemy2 minio python-multipart python-dotenv

# Development
pip install pytest pytest-asyncio httpx black ruff isort
```

## Architecture Patterns

### Recommended Project Structure
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # Pydantic-settings 配置
│   ├── database.py          # SQLAlchemy async engine
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py    # 汇总所有 v1 路由
│   │   │   └── health.py    # 健康检查端点
│   ├── models/
│   │   ├── __init__.py
│   │   └── base.py          # 基础模型类
│   ├── schemas/
│   │   └── __init__.py
│   └── services/
│       └── __init__.py
├── alembic/
│   ├── versions/
│   ├── env.py               # 异步迁移配置
│   └── alembic.ini
├── tests/
│   ├── __init__.py
│   └── conftest.py          # pytest fixtures
├── pyproject.toml           # 项目配置
├── .env.example             # 环境变量模板
├── Dockerfile
└── docker-compose.yml
```

### Pattern 1: Async Database Session
**What:** 使用 SQLAlchemy 2.0 async engine 和 async session
**When to use:** 所有数据库操作
**Example:**
```python
# Source: FastAPI docs (https://fastapi.tiangolo.com/tutorial/sql-databases/)
# app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

class Base(DeclarativeBase):
    pass

# Dependency
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### Pattern 2: Pydantic-Settings Configuration
**What:** 使用 pydantic-settings 管理环境变量
**When to use:** 应用配置
**Example:**
```python
# Source: pydantic-settings docs
# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/timecapsule"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "timecapsule"

    # App
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"

settings = Settings()
```

### Pattern 3: Alembic Async Migration Config
**What:** 配置 Alembic 支持异步数据库操作
**When to use:** 数据库迁移
**Example:**
```python
# Source: Alembic docs (https://alembic.sqlalchemy.org/en/latest/tutorial.html)
# alembic/env.py
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.config import settings
from app.database import Base
from app.models import *  # 导入所有模型

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    # ... 标准离线模式 ...

def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()

def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### Pattern 4: PostGIS Spatial Model
**What:** 使用 GeoAlchemy2 定义空间字段
**When to use:** 需要存储地理位置的模型
**Example:**
```python
# Source: GeoAlchemy2 docs
# app/models/capsule.py
from geoalchemy2 import Geometry
from sqlalchemy import Column, Integer, String, DateTime, Float, Enum
from app.database import Base

class Capsule(Base):
    __tablename__ = "capsules"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    content = Column(String(1000))
    # GCJ-02 坐标系 (中国地图标准)
    location = Column(Geometry("POINT", srid=4326), nullable=False)
    geofence_radius = Column(Float, default=100.0)  # 最小 100m
    unlock_type = Column(Enum("time", "location", "none", name="unlock_type"))
    unlock_at = Column(DateTime, nullable=True)
    visibility = Column(Enum("private", "friends", "public", name="visibility"))
    created_at = Column(DateTime, server_default=func.now())
    creator_id = Column(Integer, ForeignKey("users.id"))

    __table_args__ = (
        Index("idx_capsules_location", location, postgresql_using="gist"),
    )
```

### Anti-Patterns to Avoid

- **同步数据库操作:** 不要在 async def 中使用同步的 SQLAlchemy session，会导致阻塞事件循环
- **硬编码配置:** 不要在代码中硬编码数据库连接字符串或密钥，使用环境变量
- **忽略异步迁移:** Alembic 默认配置是同步的，必须修改 env.py 支持异步
- **缺少健康检查:** Docker Compose 中的服务应该有 healthcheck 配置，避免启动顺序问题

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 数据库连接池 | 自定义连接管理 | SQLAlchemy async engine | 连接池、事务管理、连接重用 |
| 环境变量加载 | 手动读取 .env | pydantic-settings | 类型转换、验证、嵌套配置 |
| 空间查询 | PostGIS 原生 SQL | GeoAlchemy2 | 类型安全、ORM 集成、表达式封装 |
| 数据库迁移 | 手动执行 SQL | Alembic | 版本控制、回滚、自动生成 |
| 文件上传 | 自定义存储逻辑 | MinIO + presigned URLs | S3 兼容、分布式友好、权限控制 |
| API 文档 | 手写文档 | FastAPI 内置 OpenAPI | 自动生成、交互式、同步更新 |

**Key insight:** 基础设施代码是最不值得重复造轮子的领域 —— 这些工具经过大量生产环境验证，自定义实现只会增加维护负担和 bug 风险。

## Common Pitfalls

### Pitfall 1: Alembic 异步配置缺失
**What goes wrong:** 使用默认 Alembic 配置连接 asyncpg 数据库时失败
**Why it happens:** 默认 `env.py` 使用同步引擎，无法连接 `postgresql+asyncpg://` URL
**How to avoid:** 修改 `alembic/env.py` 使用 `async_engine_from_config` 和 `asyncio.run()`
**Warning signs:** `alembic revision --autogenerate` 报错 "cannot use async engine synchronously"

### Pitfall 2: Docker 服务启动顺序
**What goes wrong:** FastAPI 启动时 PostgreSQL 尚未就绪，导致连接失败
**Why it happens:** Docker Compose 默认只保证容器启动，不保证服务就绪
**How to avoid:** 配置 `healthcheck` 和 `depends_on.condition: service_healthy`
**Warning signs:** 间歇性启动失败，日志显示 "connection refused"

### Pitfall 3: PostGIS 扩展未启用
**What goes wrong:** 创建 geometry 列时报错 "type geometry does not exist"
**Why it happens:** 使用 `postgres` 镜像而非 `postgis/postgis` 镜像，或忘记执行 `CREATE EXTENSION postgis`
**How to avoid:** 使用 `postgis/postgis` 官方镜像，扩展已预装
**Warning signs:** 迁移失败，错误信息包含 "geometry" 或 "postgis"

### Pitfall 4: Python 依赖版本冲突
**What goes wrong:** pip install 后导入模块报错，或运行时出现意外行为
**Why it happens:** 不同包依赖相同库的不同版本，pip 解析可能选择不兼容版本
**How to avoid:** 使用 `pyproject.toml` 锁定版本，定期运行 `pip-compile` 或使用 uv
**Warning signs:** `pip check` 输出冲突警告，ImportError 或 AttributeError

### Pitfall 5: 空间索引未创建
**What goes wrong:** 按位置查询胶囊性能极差
**Why it happens:** 创建表时忘记添加 GiST 索引，或索引创建语句有误
**How to avoid:** 在模型 `__table_args__` 中显式定义索引，迁移后检查 `\d+ capsules` 在 psql
**Warning signs:** `EXPLAIN ANALYZE` 显示 sequential scan

## Code Examples

### Docker Compose Configuration
```yaml
# Source: Docker Compose docs + FastAPI best practices
# docker-compose.yml
version: "3.8"

services:
  db:
    image: postgis/postgis:15-3.4-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: timecapsule
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"
      - "9001:9001"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

  api:
    build: .
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@db:5432/timecapsule
      MINIO_ENDPOINT: minio:9000
      MINIO_ACCESS_KEY: minioadmin
      MINIO_SECRET_KEY: minioadmin
    depends_on:
      db:
        condition: service_healthy
      minio:
        condition: service_healthy

volumes:
  postgres_data:
  minio_data:
```

### FastAPI Application Entry
```python
# Source: FastAPI docs
# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import settings

app = FastAPI(
    title="Time Capsule API",
    description="Campus time capsule application backend",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS for React Native
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

### Initial Migration
```python
# Source: Alembic docs
# alembic/versions/001_initial_schema.py
"""Initial schema

Revision ID: 001
Create Date: 2026-04-12
"""
from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

revision = '001'
down_revision = None

def upgrade() -> None:
    # Enable PostGIS extension (if not already enabled)
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('phone', sa.String(20), unique=True, nullable=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('display_name', sa.String(100), nullable=True),
        sa.Column('avatar_url', sa.String(500), nullable=True),
        sa.Column('role', sa.Enum('user', 'admin', name='user_role'), default='user'),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
    )
    op.create_index('idx_users_email', 'users', ['email'])

    # Capsules table
    op.create_table(
        'capsules',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(100), nullable=False),
        sa.Column('content', sa.String(1000)),
        sa.Column('location', Geometry('POINT', srid=4326), nullable=False),
        sa.Column('geofence_radius', sa.Float(), default=100.0),
        sa.Column('unlock_type', sa.Enum('time', 'location', 'none', name='unlock_type'), default='none'),
        sa.Column('unlock_at', sa.DateTime(), nullable=True),
        sa.Column('visibility', sa.Enum('private', 'friends', 'public', name='visibility'), default='private'),
        sa.Column('status', sa.Enum('draft', 'pending', 'published', 'unlocked', name='capsule_status'), default='draft'),
        sa.Column('creator_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), onupdate=sa.func.now()),
    )
    # Spatial index
    op.execute("CREATE INDEX idx_capsules_location ON capsules USING gist (location)")

    # Media references table
    op.create_table(
        'media_refs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('capsule_id', sa.Integer(), sa.ForeignKey('capsules.id', ondelete='CASCADE')),
        sa.Column('object_key', sa.String(255), nullable=False),
        sa.Column('content_type', sa.String(100)),
        sa.Column('size', sa.Integer()),
        sa.Column('order', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    # Comments table
    op.create_table(
        'comments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('capsule_id', sa.Integer(), sa.ForeignKey('capsules.id', ondelete='CASCADE')),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('content', sa.String(500), nullable=False),
        sa.Column('parent_id', sa.Integer(), sa.ForeignKey('comments.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    # Likes table
    op.create_table(
        'likes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('capsule_id', sa.Integer(), sa.ForeignKey('capsules.id', ondelete='CASCADE')),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_unique_constraint('uq_likes_capsule_user', 'likes', ['capsule_id', 'user_id'])

    # Reports table
    op.create_table(
        'reports',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('capsule_id', sa.Integer(), sa.ForeignKey('capsules.id', ondelete='CASCADE')),
        sa.Column('reporter_id', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('reason', sa.String(500)),
        sa.Column('status', sa.Enum('pending', 'reviewed', 'resolved', name='report_status'), default='pending'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )

    # Device tokens table (for push notifications)
    op.create_table(
        'device_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE')),
        sa.Column('token', sa.String(255), nullable=False),
        sa.Column('platform', sa.Enum('ios', 'android', name='platform')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_unique_constraint('uq_device_tokens_token', 'device_tokens', ['token'])

def downgrade() -> None:
    op.drop_table('device_tokens')
    op.drop_table('reports')
    op.drop_table('likes')
    op.drop_table('comments')
    op.drop_table('media_refs')
    op.drop_table('capsules')
    op.drop_table('users')
    op.execute("DROP EXTENSION IF EXISTS postgis")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| SQLAlchemy 1.4 sync | SQLAlchemy 2.0 async | 2023 | 原生异步支持，类型提示完善 |
| psycopg2 | asyncpg / psycopg3 async | 2022+ | 异步驱动，性能提升 |
| Flake8 + isort + black | Ruff + black | 2024 | Ruff 替代多个 linter，速度快 100x |
| pip + requirements.txt | uv + pyproject.toml | 2024-2025 | 依赖解析快 10-100x |
| Docker Compose v2 (standalone) | Docker Compose v5 (plugin) | 2023 | `docker compose` 替代 `docker-compose` |

**Deprecated/outdated:**
- **SQLAlchemy 1.4 style:** 使用 `Session` 而非 `AsyncSession` 的写法已过时
- **Flake8:** 被 Ruff 取代，不再需要单独配置
- **requirements.txt:** 推荐使用 pyproject.toml + uv 锁定依赖

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | asyncpg 性能优于 psycopg3 async | Alternatives Considered | 需要基准测试验证；两者性能差异可能不大 |
| A2 | PostGIS 15-3.4-alpine 镜像可用 | Docker Compose | 如果镜像不存在或有问题，需要换版本 |
| A3 | MinIO healthcheck 端点可用 | Docker Compose | 可能需要调整 healthcheck 方式 |

**验证建议:** 在实现阶段首先拉取 Docker 镜像验证可用性。

## Open Questions

1. **Python 版本选择**
   - What we know: Python 3.12.12 可用
   - What's unclear: 是否锁定 3.12 或支持 3.11+
   - Recommendation: 使用 3.12 作为目标版本，pyproject.toml 中设置 `requires-python = ">=3.11"`

2. **数据库连接池大小**
   - What we know: SQLAlchemy 默认连接池配置
   - What's unclear: 开发环境是否需要调整
   - Recommendation: 开发环境使用默认配置，生产环境根据并发需求调整

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Container runtime | ✓ | 29.2.0 | — |
| Docker Compose | Multi-container | ✓ | v5.0.2 | — |
| Python 3 | Backend runtime | ✓ | 3.12.12 | — |

**Missing dependencies with no fallback:** None

**Missing dependencies with fallback:** None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 |
| Config file | pyproject.toml (tool.pytest) |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v --cov=app` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFRA-01 | Docker Compose 启动所有服务 | smoke | `docker compose up -d && curl http://localhost:8000/health` | ❌ Wave 0 |
| INFRA-02 | Alembic 迁移可执行 | integration | `alembic upgrade head && alembic downgrade -1` | ❌ Wave 0 |
| INFRA-03 | Schema 创建成功 | integration | `pytest tests/test_schema.py -v` | ❌ Wave 0 |
| INFRA-04 | FastAPI docs 可访问 | smoke | `curl http://localhost:8000/docs` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/ -x -q`
- **Per wave merge:** `pytest tests/ -v`
- **Phase gate:** Full suite green + Docker Compose health check

### Wave 0 Gaps
- [ ] `tests/conftest.py` — pytest fixtures (test database, test client)
- [ ] `tests/test_health.py` — basic health endpoint test
- [ ] `tests/test_schema.py` — verify all tables exist
- [ ] Framework config: `[tool.pytest]` in pyproject.toml

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (Phase 2) | — |
| V3 Session Management | no (Phase 2) | — |
| V4 Access Control | no (Phase 2) | — |
| V5 Input Validation | yes | Pydantic schemas |
| V6 Cryptography | yes | python-dotenv for secrets |

### Known Threat Patterns for FastAPI + PostgreSQL

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL Injection | Tampering | SQLAlchemy parameterized queries |
| Environment disclosure | Information Disclosure | Never expose .env in version control |
| Container privilege escalation | Elevation of Privilege | Run containers as non-root user |

**Security requirements:**
- `.env` 文件必须添加到 `.gitignore`
- 使用 `.env.example` 作为模板
- 生产环境通过 secrets manager 注入敏感配置

## Sources

### Primary (HIGH confidence)
- PyPI API — package versions verified 2026-04-12
- FastAPI docs — https://fastapi.tiangolo.com/tutorial/sql-databases/
- Alembic docs — https://alembic.sqlalchemy.org/en/latest/tutorial.html
- GeoAlchemy2 docs — https://geoalchemy-2.readthedocs.io/

### Secondary (MEDIUM confidence)
- Docker Compose documentation — healthcheck configuration patterns
- PostgreSQL/PostGIS official documentation — spatial index best practices

### Tertiary (LOW confidence)
- [ASSUMED] asyncpg vs psycopg3 performance comparison — needs benchmark verification

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — All package versions verified via PyPI API
- Architecture: HIGH — Based on official documentation and established patterns
- Pitfalls: HIGH — Common issues well-documented in community

**Research date:** 2026-04-12
**Valid until:** 30 days (stable technologies)
