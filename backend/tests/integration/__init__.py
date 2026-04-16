# -*- coding: utf-8 -*-
"""
集成测试模块

本模块包含集成测试和E2E(端到端)测试,用于验证API端点和业务流程.

## 测试特点

- **API级别**: 测试HTTP端点和完整业务流程
- **业务导向**: 验证用户实际使用的功能
- **多步骤**: 包含多个API调用组成的完整场景

## 测试文件列表

### v1.5测试里程碑
- `api_test_suite.py` - v1.5测试里程碑统一测试套件
  - 59个测试用例,覆盖所有API端点
  - 8个测试类,对应Phase 02-08
  - 重点:可行性测试(功能是否工作)

### 功能模块集成测试

#### 认证与用户 (test_auth.py, test_users.py)
- `test_auth.py` - 认证流程集成测试
  - 邮箱/手机注册与登录
  - Token刷新和登出
  - 密码重置流程
  - 账户锁定机制

- `test_users.py` - 用户功能集成测试
  - 用户资料管理
  - 用户搜索
  - 统计数据

#### 胶囊核心 (test_capsules.py)
- `test_capsules.py` - 胶囊CRUD集成测试
  - 创建、读取、更新、删除胶囊
  - 发布流程
  - 可见性控制

#### 媒体上传 (test_media.py, test_media_e2e.py)
- `test_media.py` - 媒体功能集成测试
  - 预签名URL生成
  - 媒体列表和删除
  - 媒体重排序

- `test_media_e2e.py` - 媒体端到端测试
  - 完整的上传流程(presign -> 上传 -> 确认)
  - 头像上传流程
  - 访问控制验证

#### 地图与发现 (test_map.py)
- `test_map.py` - 地图功能集成测试
  - 地理边界框查询
  - 热力图数据
  - 胶囊摘要

#### 社交功能
- `test_bookmarks.py` - 书签功能集成测试
- `test_comments.py` - 评论功能集成测试
- `test_likes.py` - 点赞功能集成测试
- `test_friendships.py` - 好友功能集成测试

#### 举报与管理 (test_reports.py, test_admin.py)
- `test_reports.py` - 举报功能集成测试
- `test_admin.py` - 管理后台集成测试
  - 系统统计
  - 举报处理
  - 用户管理
  - 操作日志

## 运行方式

```bash
# 运行所有集成测试
pytest backend/tests/integration/ -v

# 运行v1.5测试里程碑
pytest backend/tests/integration/api_test_suite.py -v

# 运行特定Phase的测试
pytest backend/tests/integration/api_test_suite.py::TestPhase02Auth -v
pytest backend/tests/integration/api_test_suite.py::TestPhase03Capsules -v
# 依此类推...

# 运行特定功能模块
pytest backend/tests/integration/test_auth.py -v
pytest backend/tests/integration/test_media_e2e.py -v

# 运行所有测试(单元 + 集成)
pytest backend/tests/ -v
```

## 测试报告

```bash
# 生成HTML测试报告
pytest backend/tests/ --html=report.html

# 生成覆盖率报告
pytest backend/tests/ --cov=app --cov-report=html
```
"""
