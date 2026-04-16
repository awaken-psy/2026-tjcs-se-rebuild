# 后端测试文档

## 测试结构概览

```
backend/tests/
├── conftest.py              # 共享测试fixtures和配置
├── unit/                    # 单元测试（快速、隔离）
│   ├── __init__.py          # 单元测试模块说明
│   ├── test_health.py        # API健康检查
│   ├── test_schema.py        # 数据库schema验证
│   ├── test_rbac.py         # 权限控制测试
│   ├── test_stats.py         # 统计服务测试
│   ├── test_auth.py          # 认证端点单元测试
│   ├── test_jwt.py           # JWT令牌测试
│   ├── test_media_service.py  # 媒体服务单元测试
│   ├── test_minio_service.py # MinIO服务单元测试
│   ├── test_rate_limit.py    # 速率限制服务测试
│   ├── test_cleanup.py       # 清理任务测试
│   └── test_media_schemas.py # 媒体schema验证
└── integration/              # 集成测试（API级别、业务流程）
    ├── __init__.py           # 集成测试模块说明
    ├── api_test_suite.py     # v1.5测试里程碑统一套件
    ├── test_auth.py          # 认证流程集成测试
    ├── test_users.py         # 用户功能集成测试
    ├── test_capsules.py      # 胶囊CRUD集成测试
    ├── test_media.py         # 媒体功能集成测试
    ├── test_media_e2e.py    # 媒体端到端测试
    ├── test_map.py           # 地图功能集成测试
    ├── test_bookmarks.py      # 书签功能集成测试
    ├── test_comments.py       # 评论功能集成测试
    ├── test_likes.py         # 点赞功能集成测试
    ├── test_friendships.py    # 好友功能集成测试
    ├── test_reports.py        # 举报功能集成测试
    └── test_admin.py         # 管理后台集成测试
```

## 测试类型说明

### 1. 单元测试 (unit/)

**目的**: 验证单个函数、类或服务的独立功能

**特点**:
- ✅ 快速执行（毫秒级）
- ✅ 完全隔离，不依赖外部服务
- ✅ 使用mock/stub替代真实依赖
- ✅ 覆盖边界情况和错误处理

**覆盖范围**:
- 核心服务逻辑
- 数据验证（schema）
- 认证算法（JWT）
- 工具函数

**适用场景**:
- 代码重构前后的回归测试
- CI/CD快速验证
- 复杂算法逻辑验证

**示例**:
```python
# test_jwt.py
async def test_decode_valid_token():
    """Test that a valid token is decoded correctly."""
    token = create_token(user_id=123)
    payload = decode_token(token)
    assert payload["sub"] == "123"
```

---

### 2. 集成测试 (integration/)

**目的**: 验证API端点和完整业务流程

**特点**:
- ✅ 测试HTTP请求/响应
- ✅ 涉及数据库真实操作
- ✅ 验证多个服务协作
- ✅ 模拟真实用户操作流程

**覆盖范围**:
- 所有API端点的正常流程
- 业务功能的端到端验证
- 用户权限和访问控制
- 数据一致性

**适用场景**:
- 功能验收测试
- v1.5测试里程碑
- 发布前完整流程验证

**示例**:
```python
# test_auth.py
async def test_register_email_success(client: AsyncClient, test_user_data: dict):
    """Test successful email registration."""
    response = await client.post("/api/v1/auth/register/email", json=test_user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user_data["email"]
```

---

### 3. v1.5测试里程碑 (api_test_suite.py)

**目的**: 功能可行性验证

**特点**:
- ✅ 59个测试用例，覆盖所有API端点
- ✅ 8个测试类，对应Phase 02-08
- ✅ 专注正常流程，不包含过多错误场景
- ✅ 与TESTING-v1.5.md文档一一对应

**覆盖范围**:
- Phase 02: 认证与身份 (8个API)
- Phase 03: 胶囊核心 (8个API)
- Phase 04: 媒体上传 (8个API)
- Phase 05: 解锁与推送 (5个API)
- Phase 06: 地图与发现 (5个API)
- Phase 07: 社交与好友 (13个API)
- Phase 08: 管理后台 (7个API)

**适用场景**:
- v1.5里程碑执行
- 功能可用性验证
- 发布前功能检查

---

## 运行测试

### 运行所有测试

```bash
# 从项目根目录
cd backend

# 运行所有测试（单元 + 集成）
pytest tests/ -v

# 运行并显示进度条
pytest tests/ --tb=short

# 运行失败用例并在失败后停止
pytest tests/ -x
```

### 运行特定类型

```bash
# 只运行单元测试
pytest tests/unit/ -v

# 只运行集成测试
pytest tests/integration/ -v

# 只运行v1.5测试里程碑
pytest tests/integration/api_test_suite.py -v
```

### 运行特定模块

```bash
# 运行认证相关测试
pytest tests/unit/test_auth.py tests/integration/test_auth.py -v

# 运行胶囊相关测试
pytest tests/integration/test_capsules.py tests/integration/api_test_suite.py::TestPhase03Capsules -v

# 运行媒体相关测试
pytest tests/integration/test_media.py tests/integration/test_media_e2e.py tests/unit/test_media_service.py -v
```

### 运行特定Phase（v1.5）

```bash
# Phase 02: 认证与身份
pytest tests/integration/api_test_suite.py::TestPhase02Auth -v

# Phase 03: 胶囊核心
pytest tests/integration/api_test_suite.py::TestPhase03Capsules -v

# Phase 04: 媒体上传
pytest tests/integration/api_test_suite.py::TestPhase04Media -v

# Phase 05: 解锁与推送
pytest tests/integration/api_test_suite.py::TestPhase05Unlock -v

# Phase 06: 地图与发现
pytest tests/integration/api_test_suite.py::TestPhase06Map -v

# Phase 07: 社交与好友
pytest tests/integration/api_test_suite.py::TestPhase07Social -v

# Phase 08: 管理后台
pytest tests/integration/api_test_suite.py::TestPhase08Admin -v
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

---

## 测试Fixtures (conftest.py)

### 客户端Fixtures

| Fixture | 说明 | 返回值 |
|---------|------|--------|
| `client` | 测试客户端（未认证） | `AsyncClient` |
| `auth_client` | 已认证的测试客户端 | `AsyncClient` |
| `second_auth_client` | 独立的已认证客户端 | `AsyncClient` |
| `admin_client` | 管理员权限的测试客户端 | `AsyncClient` |

### 数据Fixtures

| Fixture | 说明 | 返回值 |
|---------|------|--------|
| `test_user_data` | 测试用户数据 | `dict` |
| `test_phone_data` | 测试手机数据 | `dict` |
| `registered_user` | 已注册的用户信息 | `dict` |

### 胶囊Fixtures

| Fixture | 说明 | 返回值 |
|---------|------|--------|
| `capsule_in_bbox` | 地图边界框内的胶囊 | `int` (capsule_id) |
| `capsule_with_tags` | 带标签的胶囊 | `int` (capsule_id) |
| `capsule_published` | 已发布的胶囊 | `int` (capsule_id) |
| `capsule_unlocked` | 已解锁的胶囊 | `int` (capsule_id) |

### 社交Fixtures

| Fixture | 说明 | 返回值 |
|---------|------|--------|
| `friends_only_capsule_with_media` | 好友可见胶囊+媒体 | `tuple` |
| `pending_friendship_capsule_with_media` | 待处理关系胶囊+媒体 | `tuple` |

---

## 测试覆盖率

### 查看当前覆盖率

```bash
pytest tests/ --cov=app --cov-report=html
```

### 目标覆盖率

| 模块 | 目标覆盖率 | 当前覆盖率 |
|------|-----------|-----------|
| app/api | 90%+ | 待测量 |
| app/services | 85%+ | 待测量 |
| app/models | 100% | 待测量 |
| app/schemas | 95%+ | 待测量 |

---

## 持续集成 (CI/CD)

### GitHub Actions示例

```yaml
name: Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio
      - name: Run unit tests
        run: pytest backend/tests/unit/ -v --cov=app --cov-report=xml
      - name: Run integration tests
        run: pytest backend/tests/integration/ -v --cov=app --cov-append --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
        with:
          files: ./coverage.xml
```

---

## 测试最佳实践

### 1. 编写测试

```python
# ✅ 好的做法：清晰的描述
async def test_user_can_register_with_valid_data(client: AsyncClient):
    """Test that a user can register with valid data."""
    # Arrange, Act, Assert

# ❌ 避免：模糊的描述
async def test_register(client):
    pass
```

### 2. 使用Fixtures

```python
# ✅ 好的做法：复用fixtures
async def test_login_success(auth_client: AsyncClient):
    response = await auth_client.post("/api/v1/auth/login", json=...)
    assert response.status_code == 200

# ❌ 避免：重复代码
async def test_login_success():
    # Register user...
    # Login user...
```

### 3. 测试数据准备

```python
# ✅ 好的做法：使用fixture准备数据
@pytest.fixture
def test_capsule():
    return {"title": "Test", "content": "Content"}

# ❌ 避免：在测试中硬编码
async def test_create():
    await client.post("/capsules", json={"title": "Test", ...})
```

### 4. 断言

```python
# ✅ 好的做法：具体断言
assert response.status_code == 200
assert data["email"] == "test@example.com"
assert "id" in data

# ❌ 避免：模糊断言
assert "ok" in response.text
```

---

## 常见问题

### Q: 如何运行单个测试文件？
```bash
pytest tests/integration/test_auth.py -v
```

### Q: 如何运行单个测试用例？
```bash
pytest tests/integration/test_auth.py::TestEmailRegistration::test_register_email_success -v
```

### Q: 如何调试失败的测试？
```bash
# 进入Python调试器
pytest tests/integration/test_auth.py::TestEmailRegistration::test_register_email_success --pdb

# 显示完整堆栈跟踪
pytest tests/integration/test_auth.py::TestEmailRegistration::test_register_email_success -vv
```

### Q: 如何跳过慢速测试？
```bash
pytest tests/ -m "not slow"
```

### Q: 如何并行运行测试？
```bash
pytest tests/ -n auto  # 需要安装pytest-xdist
```

---

## 更新日志

| 日期 | 变更 | 作者 |
|------|------|------|
| 2026-04-16 | 创建tests文件夹结构，分为unit和integration | Claude Code |
