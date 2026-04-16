# Tests目录结构

```
backend/tests/
│
├── README.md              # 测试文档（运行方式、最佳实践等）
├── STRUCTURE.md           # 本文件（目录结构说明）
├── conftest.py            # 共享测试fixtures和配置
├── __init__.py            # 测试包初始化
│
├── unit/                  # 📦 单元测试（快速、隔离）
│   ├── __init__.py       # 单元测试模块说明
│   ├── test_health.py     # ✅ API健康检查（2个测试）
│   ├── test_schema.py     # ✅ 数据库schema验证（4个测试）
│   ├── test_rbac.py      # ✅ 权限控制测试（7个测试）
│   ├── test_stats.py     # ✅ 统计服务测试
│   ├── test_auth.py      # ✅ 认证端点单元测试
│   ├── test_jwt.py       # ✅ JWT令牌测试
│   ├── test_media_service.py  # ✅ 媒体服务单元测试
│   ├── test_minio_service.py # ✅ MinIO服务单元测试
│   ├── test_rate_limit.py    # ✅ 速率限制服务测试
│   ├── test_cleanup.py       # ✅ 清理任务测试
│   └── test_media_schemas.py # ✅ 媒体schema验证
│
└── integration/           # 🔄 集成测试（API级别、业务流程）
    ├── __init__.py       # 集成测试模块说明
    ├── api_test_suite.py  # 🎯 v1.5测试里程碑统一套件
    │                      #    - 59个测试用例
    │                      #    - 8个测试类
    │                      #    - 覆盖Phase 02-08所有API
    │
    ├── test_auth.py      # 📧 认证流程集成测试
    │                      #    - 邮箱/手机注册与登录
    │                      #    - Token刷新和登出
    │                      #    - 密码重置流程
    │                      #    - 账户锁定机制
    │
    ├── test_users.py     # 👤 用户功能集成测试
    │                      #    - 用户资料管理
    │                      #    - 用户搜索
    │                      #    - 统计数据
    │
    ├── test_capsules.py  # 📦 胶囊CRUD集成测试
    │                      #    - 创建、读取、更新、删除
    │                      #    - 发布流程
    │                      #    - 可见性控制
    │
    ├── test_media.py     # 🖼️ 媒体功能集成测试
    │                      #    - 预签名URL生成
    │                      #    - 媒体列表和删除
    │                      #    - 媒体重排序
    │
    ├── test_media_e2e.py # 🖼️ 媒体端到端测试
    │                      #    - 完整上传流程
    │                      #    - 头像上传流程
    │                      #    - 访问控制验证
    │
    ├── test_map.py       # 🗺️ 地图功能集成测试
    │                      #    - 地理边界框查询
    │                      #    - 热力图数据
    │                      #    - 胶囊摘要
    │
    ├── test_bookmarks.py  # 🔖 书签功能集成测试
    ├── test_comments.py   # 💬 评论功能集成测试
    ├── test_likes.py     # 👍 点赞功能集成测试
    ├── test_friendships.py # 👥 好友功能集成测试
    ├── test_reports.py    # 🚨 举报功能集成测试
    └── test_admin.py     # 🛡️ 管理后台集成测试
                              #    - 系统统计
                              #    - 举报处理
                              #    - 用户管理
                              #    - 操作日志
```

## 文件说明

### 📄 文档文件

| 文件 | 说明 |
|------|------|
| `README.md` | 完整的测试文档，包括运行方式、覆盖率、最佳实践 |
| `STRUCTURE.md` | 目录结构说明（本文件） |
| `unit/__init__.py` | 单元测试模块说明 |
| `integration/__init__.py` | 集成测试模块说明 |

### 🔧 配置文件

| 文件 | 说明 |
|------|------|
| `conftest.py` | pytest共享fixtures和配置 |

### 📦 单元测试文件

| 文件 | 测试数量 | 主要功能 |
|------|---------|---------|
| `test_health.py` | 2 | API健康检查 |
| `test_schema.py` | 4 | 数据库schema验证 |
| `test_rbac.py` | 7 | 权限控制 |
| `test_auth.py` | ~30+ | 认证端点 |
| `test_jwt.py` | - | JWT令牌 |
| `test_media_service.py` | - | 媒体服务 |
| `test_minio_service.py` | - | MinIO服务 |
| `test_rate_limit.py` | - | 速率限制 |
| `test_cleanup.py` | - | 清理任务 |
| `test_media_schemas.py` | - | 媒体schema |
| `test_stats.py` | - | 统计服务 |

### 🔄 集成测试文件

| 文件 | 测试数量 | 主要功能 |
|------|---------|---------|
| `api_test_suite.py` | 59 | v1.5测试里程碑（Phase 02-08）|
| `test_auth.py` | ~50+ | 认证流程 |
| `test_users.py` | - | 用户功能 |
| `test_capsules.py` | - | 胶囊CRUD |
| `test_media.py` | - | 媒体功能 |
| `test_media_e2e.py` | - | 媒体E2E |
| `test_map.py` | - | 地图功能 |
| `test_bookmarks.py` | - | 书签功能 |
| `test_comments.py` | - | 评论功能 |
| `test_likes.py` | - | 点赞功能 |
| `test_friendships.py` | - | 好友功能 |
| `test_reports.py` | - | 举报功能 |
| `test_admin.py` | - | 管理后台 |

## 运行方式

### 运行所有测试

```bash
cd backend

# 运行所有测试（单元 + 集成）
pytest tests/ -v

# 运行并显示进度条
pytest tests/ --tb=short

# 运行失败用例并在失败后停止
pytest tests/ -x
```

### 运行单元测试

```bash
# 运行所有单元测试
pytest tests/unit/ -v

# 运行特定单元测试文件
pytest tests/unit/test_health.py -v
pytest tests/unit/test_schema.py -v
```

### 运行集成测试

```bash
# 运行所有集成测试
pytest tests/integration/ -v

# 运行v1.5测试里程碑
pytest tests/integration/api_test_suite.py -v

# 运行特定Phase（v1.5）
pytest tests/integration/api_test_suite.py::TestPhase02Auth -v
pytest tests/integration/api_test_suite.py::TestPhase03Capsules -v
# ...依此类推
```

### 生成测试报告

```bash
# 生成HTML报告
pytest tests/ --html=report.html --self-contained-html

# 生成覆盖率报告
pytest tests/ --cov=app --cov-report=html --cov-report=term

# 生成JUnit XML报告（用于CI/CD）
pytest tests/ --junitxml=report.xml
```

## 测试分类

### 按测试类型

| 类型 | 位置 | 速度 | 覆盖范围 |
|------|------|------|-----------|
| 单元测试 | `unit/` | 快速 (毫秒) | 函数/类级别 |
| 集成测试 | `integration/` | 中等 (秒级) | API/业务流程 |
| E2E测试 | `integration/test_media_e2e.py` | 较慢 | 端到端场景 |

### 按测试目的

| 目的 | 对应文件 | 说明 |
|------|----------|------|
| 基础设施 | `test_health.py`, `test_schema.py` | 验证系统基础可用 |
| 安全认证 | `test_auth.py`, `test_jwt.py`, `test_rbac.py` | 验证安全机制 |
| 核心功能 | `test_capsules.py`, `test_users.py` | 验证核心业务功能 |
| 媒体功能 | `test_media.py`, `test_media_e2e.py` | 验证媒体上传流程 |
| 社交功能 | `test_bookmarks.py`, `test_comments.py`, `test_likes.py`, `test_friendships.py` | 验证社交功能 |
| 管理功能 | `test_admin.py`, `test_reports.py` | 验证管理功能 |
| 地图功能 | `test_map.py` | 验证地图和发现功能 |
| 服务层 | `test_media_service.py`, `test_minio_service.py`, `test_rate_limit.py` | 验证服务逻辑 |

---

**最后更新:** 2026-04-16
