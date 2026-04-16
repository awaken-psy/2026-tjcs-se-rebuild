# 单元测试模块

本模块包含单元测试，用于验证各个服务和组件的独立功能。

## 测试特点

- **隔离性**: 每个测试独立运行，不依赖外部状态
- **快速**: 主要测试单个函数或类，执行速度快
- **覆盖边界**: 包括正常流程和错误场景

## 测试文件列表

### 核心设施 (test_*)
- `test_health.py` - API健康检查测试
- `test_schema.py` - 数据库schema和索引验证
- `test_rbac.py` - 基于角色的访问控制测试
- `test_stats.py` - 统计服务测试

### 认证与安全 (test_auth.py, test_jwt.py)
- `test_auth.py` - 认证端点测试（注册、登录、登出、密码重置）
- `test_jwt.py` - JWT令牌生成和验证测试

### 服务层 (test_*_service.py)
- `test_media_service.py` - 媒体服务测试
- `test_minio_service.py` - MinIO对象存储服务测试
- `test_rate_limit.py` - 速率限制服务测试
- `test_cleanup.py` - 清理任务测试

### Schema验证 (test_*_schemas.py)
- `test_media_schemas.py` - 媒体schema验证测试

## 运行方式

```bash
# 运行所有单元测试
pytest backend/tests/unit/ -v

# 运行特定文件
pytest backend/tests/unit/test_health.py -v

# 运行特定测试
pytest backend/tests/unit/test_auth.py::TestEmailRegistration::test_register_email_success -v
```
