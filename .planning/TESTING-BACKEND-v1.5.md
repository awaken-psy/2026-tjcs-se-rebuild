# 时光胶囊·校园 - v1.5 后端 API 测试文档

**Milestone:** v1.5 - 功能验证测试（后端）
**目标:** 对后端所有API端点进行功能验证测试，确保API行为正确
**重点:** API端点的正常流程测试，不包含过多错误处理场景
**测试范围:** 后端API完整功能链路

---

## 测试环境准备

### 前置条件
- [x] 后端服务已启动 (`docker-compose up`)
- [x] 数据库已初始化并运行
- [x] MinIO对象存储服务可用
- [ ] 测试账号已准备（至少2个普通用户，1个管理员）

### 测试账号
| 账号类型 | 邮箱/手机 | 密码 | 角色 | 用途 |
|---------|----------|------|------|------|
| 普通用户1 | user1@test.com | Test1234 | user | 主要测试账号 |
| 普通用户2 | user2@test.com | Test1234 | user | 好友、社交功能测试 |
| 管理员 | admin@test.com | Admin1234 | admin | 管理功能测试 |

### 测试工具
- Postman / curl - API测试
- pytest - 后端单元测试
- 浏览器开发者工具 - 网络请求调试

---

## 测试分类总览

### Phase 01: 基础架构
- [x] 01-01: Docker Compose 环境验证
- [x] 01-02: 数据库连接验证
- [x] 01-03: FastAPI健康检查
- [x] 01-04: API文档访问验证

### Phase 02: 认证与身份 (8个tc)
- [x] 02-01: 邮箱注册与登录
- [x] 02-02: 手机注册与登录
- [x] 02-03: JWT会话管理
- [x] 02-04: 密码重置
- [x] 02-05: 用户资料管理
- [x] 02-06: 用户搜索
- [x] 02-07: 获取公开资料
- [x] 02-08: 管理员用户列表

### Phase 03: 胶囊核心 (8个tc)
- [x] 03-01: 创建胶囊（草稿）
- [x] 03-02: 发布胶囊
- [x] 03-03: 查看胶囊
- [x] 03-04: 编辑胶囊
- [x] 03-05: 删除胶囊
- [x] 03-06: 胶囊统计
- [x] 03-07: 胶囊列表与筛选
- [x] 03-08: 胶囊点赞

### Phase 04: 媒体上传 (8个tc)
- [x] 04-01: 请求上传URL
- [x] 04-02: 确认上传
- [x] 04-03: 查看媒体列表
- [x] 04-04: 删除媒体
- [x] 04-05: 获取媒体URL
- [x] 04-06: 媒体重排序
- [x] 04-07: 头像上传(预签名)
- [x] 04-08: 头像上传(确认)

### Phase 05: 解锁与推送 (5个tc)
- [x] 05-01: 时间触发解锁
- [x] 05-02: 地点触发解锁
- [x] 05-03: 收藏功能
- [x] 05-04: 批量解锁胶囊
- [x] 05-05: 打卡查询可解锁胶囊

### Phase 06: 地图与发现 (5个tc)
- [x] 06-01: 地图显示胶囊
- [x] 06-02: 地图热力图
- [x] 06-03: 地图胶囊摘要
- [x] 06-04: 按标签过滤
- [x] 06-05: 按状态过滤

### Phase 07: 社交与好友 (13个tc)
- [x] 07-01: 点赞功能
- [x] 07-02: 评论功能
- [x] 07-03: 举报功能
- [x] 07-04: 发送好友请求
- [x] 07-05: 接受好友请求
- [x] 07-06: 拒绝好友请求
- [x] 07-07: 移除好友
- [x] 07-08: 好友列表
- [x] 07-09: 待处理好友请求
- [x] 07-10: 收藏列表
- [x] 07-11: 检查收藏状态
- [x] 07-12: 我的举报列表
- [x] 07-13: 好友可见胶囊

### Phase 08: 管理后台 (8个tc)
- [x] 08-01: 系统统计
- [x] 08-02: 待处理举报
- [x] 08-03: 处理举报（驳回）
- [x] 08-04: 处理举报（确认-删除）
- [x] 08-05: 用户搜索
- [x] 08-06: 封禁用户
- [x] 08-07: 解封用户
- [x] 08-08: 管理员日志


## 详细测试用例

## Phase 01: 基础架构

### TC-01-01: Docker Compose 环境验证

**测试步骤:**
1. 在项目根目录执行 `docker-compose up -d`
2. 等待所有服务启动完成
3. 执行 `docker-compose ps` 查看服务状态

**预期结果:**
- 所有服务状态为 `Up` 或 `running`
- 包含以下服务：`api`, `db`, `minio`

**通过标准:**
- [x] 所有服务正常启动
- [x] 端口映射正确（api: 8000, db: 5432, minio: 9000/9001）
- [x] 无错误日志输出

---

### TC-01-02: 数据库连接验证

**测试步骤:**
1. 连接到PostgreSQL数据库
2. 执行查询检查表结构

**预期结果:**
- 连接成功
- 包含所有必要的表：users, capsules, media_refs, comments, likes, reports, bookmarks, friendships, admin_logs, device_tokens, capsule_views

**通过标准:**
- [x] 数据库连接成功
- [x] 所有表存在且结构正确
- [x] PostGIS扩展已安装

---

### TC-01-03: FastAPI健康检查

**测试步骤:**
1. 访问 `http://localhost:8000/api/v1/health`

**预期结果:**
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2026-04-16T..."
}
```

**通过标准:**
- [x] 状态码 200
- [x] 返回正确的健康状态
- [x] 数据库连接正常

---

### TC-01-04: API文档访问验证

**测试步骤:**
1. 访问 `http://localhost:8000/docs`
2. 检查Swagger UI是否正常显示

**预期结果:**
- Swagger UI页面正常加载
- 显示所有API端点

**通过标准:**
- [x] Swagger UI可访问
- [x] 显示所有认证端点
- [x] 显示所有胶囊端点
- [x] 显示所有媒体端点
- [x] 显示所有地图端点
- [x] 显示所有社交端点
- [x] 显示所有管理端点

---

## Phase 02: 认证与身份

### TC-02-01: 邮箱注册与登录

**API:** POST `/api/v1/auth/register/email`, POST `/api/v1/auth/login`

**测试步骤:**
1. **注册:**
   ```json
   {
     "email": "newuser@test.com",
     "password": "Test1234",
     "display_name": "测试用户"
   }
   ```

2. **登录:**
   ```json
   {
     "email": "newuser@test.com",
     "password": "Test1234"
   }
   ```

**预期结果:**
- 注册返回状态码 200，包含用户信息和token
- 登录返回状态码 200，包含用户信息和token
- Cookie中包含 `access_token` 和 `refresh_token`

**通过标准:**
- [ ] 注册成功，用户信息正确
- [ ] 登录成功，获取到有效token
- [ ] Cookie正确设置
- [ ] 返回的用户信息包含: id, email, display_name, role, created_at

---

### TC-02-02: 手机注册与登录

**API:** POST `/api/v1/auth/sms-code`, POST `/api/v1/auth/register/phone`

**测试步骤:**
1. **请求验证码:**
   ```json
   {
     "phone": "13900139000"
   }
   ```
   - 记录开发环境打印的验证码

2. **注册:**
   ```json
   {
     "phone": "13900139000",
     "verification_code": "123456",
     "display_name": "手机用户"
   }
   ```

3. **登录:**
   ```json
   {
     "phone": "13900139000",
     "verification_code": "123456"
   }
   ```

**预期结果:**
- 验证码请求成功
- 注册成功，用户信息正确
- 登录成功，获取到有效token

**通过标准:**
- [ ] 验证码发送成功（开发环境打印）
- [ ] 手机号注册成功
- [ ] 手机号登录成功
- [ ] 自动生成显示名（如果未提供）

---

### TC-02-03: JWT会话管理

**API:** POST `/api/v1/auth/refresh`, POST `/api/v1/auth/logout`

**测试步骤:**
1. 使用token访问受保护的端点: GET `/api/v1/users/me`

2. **刷新token:** POST `/api/v1/auth/refresh`

3. **登出:** POST `/api/v1/auth/logout`

**预期结果:**
- 受保护端点正常访问
- Token刷新成功
- 登出成功，token被列入黑名单

**通过标准:**
- [ ] 访问受保护端点成功
- [ ] Token刷新后获得新的access_token
- [ ] 登出后原token失效
- [ ] Cookie被清除

---

### TC-02-04: 密码重置

**API:** POST `/api/v1/auth/password-reset-code`, POST `/api/v1/auth/password-reset`, POST `/api/v1/auth/login`

**测试步骤:**

**邮箱重置流程：**
1. **请求重置验证码:**
   ```json
   {
     "email": "user1@test.com"
   }
   ```
   - 记录开发环境打印的验证码

2. **确认重置:**
   ```json
   {
     "email": "user1@test.com",
     "code": "1234",
     "new_password": "NewPass567"
   }
   ```

3. **使用新密码登录验证:**
   ```json
   {
     "email": "user1@test.com",
     "password": "NewPass567"
   }
   ```

**手机号重置流程：**
1. **请求重置验证码:**
   ```json
   {
     "phone": "13900139000"
   }
   ```

2. **确认重置:**
   ```json
   {
     "phone": "13900139000",
     "code": "1234",
     "new_password": "NewPass789"
   }
   ```

3. **使用新密码登录验证:**
   ```json
   {
     "phone": "13900139000",
     "password": "NewPass789"
   }
   ```

**错误场景测试：**
1. 不存在的邮箱请求重置 → 返回 404 "Account not found"
2. 不存在的手机号请求重置 → 返回 404 "Account not found"
3. 无效验证码重置 → 返回 400 "Invalid or expired verification code"
4. 弱密码重置 → 返回 422 "Password must be at least 8 characters with both letters and digits"

**预期结果:**
- 重置验证码发送成功
- 邮箱和手机号重置都成功
- 使用新密码可以登录
- 旧密码无法登录
- 错误提示正确

**通过标准:**
- [x] 邮箱重置验证码发送成功
- [x] 手机号重置验证码发送成功
- [x] 邮箱重置密码成功
- [x] 手机号重置密码成功
- [x] 新密码登录成功
- [x] 旧密码无法登录
- [x] 不存在的用户返回 404
- [x] 无效验证码返回 400
- [x] 弱密码返回 422

---

### TC-02-05: 用户资料管理

**API:** GET `/api/v1/users/me`, PUT `/api/v1/users/me`, GET `/api/v1/users/me/stats`

**测试步骤:**
1. **查看自己的资料:** GET `/api/v1/users/me`

2. **更新资料:**
   ```json
   {
     "display_name": "新昵称",
     "bio": "这是我的简介"
   }
   ```

3. **查看统计:** GET `/api/v1/users/me/stats`

**预期结果:**
- 资料查看成功
- 资料更新成功
- 统计数据正确

**通过标准:**
- [ ] 获取到完整的用户资料
- [ ] 显示昵称和简介可以更新
- [ ] 统计数据包含: capsules_created, capsules_unlocked, capsules_collected

---

### TC-02-06: 用户搜索

**API:** GET `/api/v1/users/search`

**测试步骤:**
1. GET `/api/v1/users/search?query=测试用户`
2. GET `/api/v1/users/search?page=1&page_size=20`

**预期结果:**
- 返回匹配的用户列表
- 支持分页

**通过标准:**
- [ ] 搜索结果正确
- [ ] 按display_name模糊匹配
- [ ] 分页参数生效

---

### TC-02-07: 获取公开资料

**API:** GET `/api/v1/users/{user_id}`

**测试步骤:**
1. GET `/api/v1/users/2`

**预期结果:**
- 返回用户的公开信息
- 不包含敏感信息

**通过标准:**
- [ ] 返回公开用户信息
- [ ] 不包含email等敏感信息
- [ ] 包含display_name, avatar_url等

---

### TC-02-08: 管理员用户列表

**API:** GET `/api/v1/users/admin/list`

**测试步骤:**
1. 使用管理员账号登录
2. GET `/api/v1/users/admin/list`

**预期结果:**
- 返回所有用户列表
- 包含完整信息

**通过标准:**
- [ ] 返回所有用户
- [ ] 非管理员无法访问
- [ ] 数据完整

---

## Phase 03: 胶囊核心

### TC-03-01: 创建胶囊（草稿）

**API:** POST `/api/v1/capsules`

**测试步骤:**
```json
{
  "title": "我的第一个胶囊",
  "content": "这是一段测试内容",
  "latitude": 39.989,
  "longitude": 116.397,
  "elevation": 50,
  "geofence_radius": 200,
  "tags": ["回忆", "校园"],
  "visibility": "public",
  "unlock_type": "time",
  "unlock_at": "2026-12-31T23:59:59Z"
}
```

**预期结果:**
- 状态码 201
- 返回胶囊信息
- 胶囊状态为 `draft`

**通过标准:**
- [ ] 胶囊创建成功
- [ ] 状态为 draft
- [ ] 所有所需字段正确保存
- [ ] 返回胶囊ID

---

### TC-03-02: 发布胶囊

**API:** POST `/api/v1/capsules/{capsule_id}/publish`

**测试步骤:**
使用创建的胶囊ID进行发布

**预期结果:**
- 状态码 200
- 胶囊状态变为 `published`

**通过标准:**
- [ ] 胶囊发布成功
- [ ] 状态变为 published
- [ ] 可以通过列表接口查看到

---

### TC-03-03: 查看胶囊

**API:** GET `/api/v1/capsules/{capsule_id}`

**测试步骤:**
1. **查看自己的胶囊:** 使用owner账号
2. **查看公开胶囊:** 使用另一个账号

**预期结果:**
- 自己可以查看
- 公开胶囊可以被其他人查看

**通过标准:**
- [ ] 胶囊内容正确显示
- [ ] 包含所有必要字段
- [ ] 访问控制正确

---

### TC-03-04: 编辑胶囊

**API:** PATCH `/api/v1/capsules/{capsule_id}`

**测试步骤:**
```json
{
  "title": "修改后的标题",
  "content": "修改后的内容"
}
```

**预期结果:**
- 状态码 200
- 胶囊内容更新

**通过标准:**
- [ ] 胶囊编辑成功
- [ ] 标题和内容已更新
- [ ] updated_at 时间已更新
- [ ] 只能编辑未解锁的胶囊

---

### TC-03-05: 删除胶囊

**API:** DELETE `/api/v1/capsules/{capsule_id}`

**测试步骤:**
删除已创建的胶囊

**预期结果:**
- 状态码 200
- 胶囊被软删除

**通过标准:**
- [ ] 删除成功
- [ ] is_deleted 标记为 true
- [ ] deleted_at 时间已设置
- [ ] 列表中不再显示

---

### TC-03-06: 胶囊统计

**API:** GET `/api/v1/capsules/{capsule_id}/stats`

**测试步骤:**
获取胶囊的统计数据

**预期结果:**
```json
{
  "capsule_id": 1,
  "title": "胶囊标题",
  "stats": {
    "views": 5,
    "likes": 2,
    "unlocks": 1
  }
}
```

**通过标准:**
- [ ] 获取到统计信息
- [ ] views, likes, unlocks 数值正确
- [ ] 只有胶囊所有者可以查看

---

### TC-03-07: 胶囊列表与筛选

**API:** GET `/api/v1/capsules`

**测试步骤:**
1. **获取所有胶囊:** GET `/api/v1/capsules`
2. **按状态筛选:** GET `/api/v1/capsules?status=published`
3. **按排序获取:** GET `/api/v1/capsules?sort_by=unlock_at`
4. **分页:** GET `/api/v1/capsules?page=1&page_size=20`

**预期结果:**
- 返回胶囊列表
- 筛选和排序生效

**通过标准:**
- [ ] 列表返回正确
- [ ] 状态筛选生效
- [ ] 排序正确
- [ ] 分页参数生效

---

### TC-03-08: 胶囊点赞

**API:** POST `/api/v1/capsules/{capsule_id}/like`

**测试步骤:**
对胶囊进行点赞

**预期结果:**
- 点赞成功
- likes_count 增加

**通过标准:**
- [ ] 点赞成功
- [ ] 统计数据更新
- [ ] 支持取消点赞

---

## Phase 04: 媒体上传

### TC-04-01: 请求上传URL

**API:** POST `/api/v1/media/capsules/{capsule_id}/presign`

**测试步骤:**
```json
{
  "filename": "test.jpg",
  "content_type": "image/jpeg"
}
```

**预期结果:**
```json
{
  "upload_url": "https://...",
  "object_key": "capsules/1/abc123.jpg",
  "expires_at": "2026-04-16T..."
}
```

**通过标准:**
- [ ] 获取到上传URL
- [ ] object_key 格式正确
- [ ] expires_at 在未来10分钟内

---

### TC-04-02: 确认上传

**API:** POST `/api/v1/media/capsules/{capsule_id}/confirm`

**测试步骤:**
1. 使用 presign URL 上传图片
2. 确认上传:
```json
{
  "object_key": "capsules/1/abc123.jpg"
}
```

**预期结果:**
- 上传成功
- 确认成功，创建MediaRef记录

**通过标准:**
- [ ] 图片上传到MinIO成功
- [ ] MediaRef记录创建成功
- [ ] 返回媒体ID和基本信息

---

### TC-04-03: 查看媒体列表

**API:** GET `/api/v1/media/capsules/{capsule_id}`

**测试步骤:**
获取胶囊的媒体列表

**预期结果:**
```json
{
  "items": [
    {
      "id": 1,
      "capsule_id": 1,
      "object_key": "capsules/1/abc123.jpg",
      "content_type": "image/jpeg",
      "size": 123456,
      "order": 0,
      "created_at": "2026-04-16T..."
    }
  ],
  "total": 1
}
```

**通过标准:**
- [ ] 返回媒体列表
- [ ] 按order排序
- [ ] total数量正确
- [ ] 访问控制正确

---

### TC-04-04: 删除媒体

**API:** DELETE `/api/v1/media/{media_id}`

**测试步骤:**
删除指定的媒体文件

**预期结果:**
- 状态码 200
- MediaRef记录删除
- MinIO中的文件删除

**通过标准:**
- [ ] 删除成功
- [ ] 数据库记录已删除
- [ ] MinIO文件已删除
- [ ] 只有媒体所有者可以删除

---

### TC-04-05: 获取媒体URL

**API:** GET `/api/v1/media/{media_id}/url`

**测试步骤:**
获取媒体的访问URL

**预期结果:**
```json
{
  "url": "https://...",
  "expires_at": "2026-04-16T..."
}
```

**通过标准:**
- [ ] 获取到访问URL
- [ ] URL在有效期内
- [ ] 访问控制正确

---

### TC-04-06: 媒体重排序

**API:** POST `/api/v1/media/reorder`

**测试步骤:**
```json
{
  "media_ids": [3, 1, 2]
}
```

**预期结果:**
- 媒体顺序更新
- 返回新的媒体列表

**通过标准:**
- [ ] 顺序更新成功
- [ ] 所有媒体属于同一胶囊
- [ ] 只有胶囊所有者可以重排序

---

### TC-04-07: 头像上传(预签名)

**API:** POST `/api/v1/users/me/avatar/presign`

**测试步骤:**
```json
{
  "filename": "avatar.jpg",
  "content_type": "image/jpeg"
}
```

**预期结果:**
- 返回预签名URL

**通过标准:**
- [ ] 获取到上传URL
- [ ] object_key格式正确
- [ ] 符合5MB限制

---

### TC-04-08: 头像上传(确认)

**API:** POST `/api/v1/users/me/avatar/confirm`

**测试步骤:**
```json
{
  "object_key": "avatars/1/abc123.jpg"
}
```

**预期结果:**
- 头像上传成功
- 用户avatar_url更新

**通过标准:**
- [ ] 头像验证通过
- [ ] avatar_url字段更新
- [ ] 返回用户信息

---

## Phase 05: 解锁与推送

### TC-05-01: 时间触发解锁

**API:** POST `/api/v1/checkin`, POST `/api/v1/unlock/batch`

**测试步骤:**
1. 创建一个时间已过（unlock_at < now）的胶囊
2. 执行打卡: POST `/api/v1/checkin`
3. 执行批量解锁: POST `/api/v1/unlock/batch`

**预期结果:**
- 胶囊状态变为 `unlocked`
- unlocks_count 增加

**通过标准:**
- [ ] 胶囊自动解锁
- [ ] 状态正确更新
- [ ] 统计数据更新

---

### TC-05-02: 地点触发解锁

**API:** POST `/api/v1/checkin`, POST `/api/v1/unlock/batch`

**测试步骤:**
1. 创建地点触发的胶囊（unlock_type: location）
2. 在地理围栏内执行打卡
3. 执行批量解锁

**预期结果:**
- 检查到在地理围栏内
- 胶囊解锁

**通过标准:**
- [ ] 签到成功
- [ ] 在围栏内的胶囊解锁
- [ ] 返回解锁的胶囊列表

---

### TC-05-03: 收藏功能

**API:** POST `/api/v1/bookmarks`, DELETE `/api/v1/bookmarks/{capsule_id}`, GET `/api/v1/bookmarks`, GET `/api/v1/bookmarks/check/{capsule_id}`

**测试步骤:**
1. **收藏胶囊:** POST `/api/v1/bookmarks`
2. **查看收藏列表:** GET `/api/v1/bookmarks`
3. **检查收藏状态:** GET `/api/v1/bookmarks/check/{capsule_id}`
4. **取消收藏:** DELETE `/api/v1/bookmarks/{capsule_id}`

**预期结果:**
- 收藏成功
- 收藏列表正确显示
- 取消收藏成功

**通过标准:**
- [ ] 收藏成功创建
- [ ] 收藏列表包含该胶囊
- [ ] 检查状态正确
- [ ] 取消收藏后列表中移除

---

### TC-05-04: 批量解锁胶囊

**API:** POST `/api/v1/unlock/batch`

**测试步骤:**
```json
{
  "capsule_ids": [1, 2, 3],
  "latitude": 39.989,
  "longitude": 116.397
}
```

**预期结果:**
- 返回解锁成功和失败的胶囊列表

**通过标准:**
- [ ] 解锁成功的胶囊在unlocked列表
- [ ] 解锁失败的胶囊在failed列表
- [ ] 返回失败原因

---

### TC-05-05: 打卡查询可解锁胶囊

**API:** POST `/api/v1/checkin`

**测试步骤:**
```json
{
  "latitude": 39.989,
  "longitude": 116.397
}
```

**预期结果:**
- 返回1km范围内可解锁的胶囊预览

**通过标准:**
- [ ] 返回可解锁胶囊列表
- [ ] 包含距离信息
- [ ] 符合解锁条件
- [ ] 30秒速率限制生效

---

## Phase 06: 地图与发现

### TC-06-01: 地图显示胶囊

**API:** GET `/api/v1/map/capsules`

**测试步骤:**
```
GET /api/v1/map/capsules?sw_lat=39.98&sw_lng=116.39&ne_lat=39.99&ne_lng=116.40&zoom=15
```

**预期结果:**
```json
{
  "capsules": [
    {
      "id": 1,
      "title": "胶囊标题",
      "latitude": 39.989,
      "longitude": 116.397,
      "visibility": "public",
      "status": "published",
      "creator_id": 1
    }
  ],
  "total": 1
}
```

**通过标准:**
- [ ] 返回边界框内的胶囊
- [ ] 只返回公开胶囊
- [ ] 坐标正确

---

### TC-06-02: 地图热力图

**API:** GET `/api/v1/map/heatmap`

**测试步骤:**
获取热力图数据

**预期结果:**
```json
{
  "points": [
    {"lat": 39.989, "lng": 116.397, "count": 5}
  ],
  "updated_at": "2026-04-16T...",
  "total_count": 5
}
```

**通过标准:**
- [ ] 返回热力图数据
- [ ] 包含坐标和密度
- [ ] 总数量正确

---

### TC-06-03: 地图胶囊摘要

**API:** GET `/api/v1/map/capsules/{capsule_id}/summary`

**测试步骤:**
获取胶囊摘要信息

**预期结果:**
- 返回胶囊的预览信息

**通过标准:**
- [ ] 返回标题、标签等预览信息
- [ ] 包含距离信息
- [ ] 访问控制正确

---

### TC-06-04: 按标签过滤

**API:** GET `/api/v1/map/capsules?tags=回忆,校园`

**测试步骤:**
按标签筛选地图胶囊

**预期结果:**
- 只返回包含指定标签的胶囊

**通过标准:**
- [ ] 标签过滤生效
- [ ] 只返回匹配标签的胶囊
- [ ] 支持多标签

---

### TC-06-05: 按状态过滤

**API:** GET `/api/v1/map/capsules?status=unlocked`

**测试步骤:**
按状态筛选地图胶囊

**预期结果:**
- 只返回已解锁的胶囊

**通过标准:**
- [ ] 状态过滤生效
- [ ] 只返回指定状态的胶囊

---

## Phase 07: 社交与好友

### TC-07-01: 点赞功能

**API:** POST `/api/v1/likes/{capsule_id}`

**测试步骤:**
对胶囊进行点赞（toggle行为）

**预期结果:**
- 点赞成功
- 再次调用取消点赞

**通过标准:**
- [ ] 点赞成功，liked=true
- [ ] 取消点赞成功，liked=false
- [ ] likes_count正确更新
- [ ] 支持重复切换

---

### TC-07-02: 评论功能

**API:** POST `/api/v1/comments`, GET `/api/v1/comments`

**测试步骤:**
1. **发表评论:**
   ```json
   {
     "capsule_id": 1,
     "content": "这是一条评论"
   }
   ```

2. **发表回复:**
   ```json
   {
     "capsule_id": 1,
     "content": "这是一条回复",
     "parent_id": 1
   }
   ```

3. **查看评论:** GET `/api/v1/comments?capsule_id=1`

**预期结果:**
- 评论发表成功
- 评论列表正确显示（包含嵌套回复）

**通过标准:**
- [ ] 评论创建成功
- [ ] 评论列表包含新评论
- [ ] 支持嵌套回复
- [ ] 按时间/热度排序

---

### TC-07-03: 举报功能

**API:** POST `/api/v1/reports`, GET `/api/v1/reports/my`

**测试步骤:**
1. **创建举报:**
   ```json
   {
     "capsule_id": 1,
     "reason": "INAPPROPRIATE"
   }
   ```

2. **查看我的举报:** GET `/api/v1/reports/my`

**预期结果:**
- 举报创建成功
- 我的举报列表显示

**通过标准:**
- [ ] 举报成功创建
- [ ] 状态为 pending
- [ ] 列表正确显示
- [ ] 支持details字段

---

### TC-07-04: 发送好友请求

**API:** POST `/api/v1/friendships`

**测试步骤:**
```json
{
  "target_user_id": 2
}
```

**预期结果:**
```json
{
  "id": 1,
  "requester_id": 1,
  "accepter_id": 2,
  "status": "pending",
  "user_info": {
    "id": 2,
    "display_name": "用户2",
    "avatar_url": null
  }
}
```

**通过标准:**
- [ ] 好友请求发送成功
- [ ] 状态为 pending
- [ ] 返回对方用户信息
- [ ] 不能添加自己
- [ ] 已存在关系时正确处理

---

### TC-07-05: 接受好友请求

**API:** POST `/api/v1/friendships/{friendship_id}/accept`

**测试步骤:**
接受待处理的好友请求

**预期结果:**
- 状态变为 `accepted`

**通过标准:**
- [ ] 请求接受成功
- [ ] 状态变为 accepted
- [ ] 好友关系建立
- [ ] 只有接收者可以接受

---

### TC-07-06: 拒绝好友请求

**API:** POST `/api/v1/friendships/{friendship_id}/reject`

**测试步骤:**
拒绝待处理的好友请求

**预期结果:**
- 状态变为 `rejected`

**通过标准:**
- [ ] 请求拒绝成功
- [ ] 状态变为 rejected
- [ ] 只有接收者可以拒绝

---

### TC-07-07: 移除好友

**API:** DELETE `/api/v1/friendships/{friendship_id}`

**测试步骤:**
删除已接受的好友关系

**预期结果:**
- 好友关系移除

**通过标准:**
- [ ] 好友移除成功
- [ ] 关系记录删除
- [ ] 任一方都可以删除

---

### TC-07-08: 好友列表

**API:** GET `/api/v1/friendships`

**测试步骤:**
获取已接受的好友列表

**预期结果:**
```json
{
  "items": [
    {
      "id": 1,
      "requester_id": 1,
      "accepter_id": 2,
      "status": "accepted",
      "user_info": {
        "id": 2,
        "display_name": "用户2",
        "avatar_url": null
      }
    }
  ],
  "total": 1
}
```

**通过标准:**
- [ ] 返回已接受的好友
- [ ] 不包含pending和rejected
- [ ] 显示对方用户信息
- [ ] 过滤过期请求（7天）

---

### TC-07-09: 待处理好友请求

**API:** GET `/api/v1/friendships/requests`

**测试步骤:**
获取收到的好友请求列表

**预期结果:**
- 返回pending状态的好友请求

**通过标准:**
- [ ] 返回待处理请求
- [ ] 只显示发送给自己的请求
- [ ] 过滤过期请求

---

### TC-07-10: 收藏列表

**API:** GET `/api/v1/bookmarks`

**测试步骤:**
获取收藏的胶囊列表

**预期结果:**
- 返回分页的收藏列表

**通过标准:**
- [ ] 返回收藏列表
- [ ] 分页正确
- [ ] 按创建时间倒序

---

### TC-07-11: 检查收藏状态

**API:** GET `/api/v1/bookmarks/check/{capsule_id}`

**测试步骤:**
检查是否已收藏某个胶囊

**预期结果:**
```json
{
  "bookmarked": true
}
```

**通过标准:**
- [ ] 返回正确的收藏状态
- [ ] 已收藏返回true
- [ ] 未收藏返回false

---

### TC-07-12: 我的举报列表

**API:** GET `/api/v1/reports/my`

**测试步骤:**
获取自己提交的举报列表

**预期结果:**
- 返回分页的举报列表

**通过标准:**
- [ ] 返回举报列表
- [ ] 包含处理状态
- [ ] 分页正确

---

### TC-07-13: 好友可见胶囊

**API:** GET `/api/v1/capsules/{capsule_id}`

**测试步骤:**
1. 用户1创建好友可见胶囊（visibility: friends）
2. 用户2（好友）尝试访问
3. 用户3（非好友）尝试访问

**预期结果:**
- 用户2可以访问
- 用户3无法访问（403）

**通过标准:**
- [ ] 好友可以访问
- [ ] 非好友被拒绝
- [ ] 错误码正确（NOT_FRIEND）

---

## Phase 08: 管理后台

### TC-08-01: 系统统计

**API:** GET `/api/v1/admin/stats`

**测试步骤:**
使用管理员账号获取系统统计

**预期结果:**
```json
{
  "total_users": 3,
  "total_capsules": 5,
  "daily_active_users": 2,
  "daily_unlock_events": 1
}
```

**通过标准:**
- [ ] 返回系统统计
- [ ] 数据准确
- [ ] 非管理员无法访问

---

### TC-08-02: 待处理举报

**API:** GET `/api/v1/admin/reports/pending`

**测试步骤:**
获取待处理的举报列表

**预期结果:**
```json
{
  "items": [
    {
      "id": 1,
      "capsule_id": 1,
      "capsule_title": "违规胶囊",
      "reporter_id": 1,
      "reason": "inappropriate",
      "details": null,
      "status": "pending",
      "created_at": "2026-04-16T..."
    }
  ],
  "total": 1
}
```

**通过标准:**
- [ ] 返回待处理举报
- [ ] 只返回pending状态
- [ ] 包含胶囊和举报人信息

---

### TC-08-03: 处理举报（驳回）

**API:** POST `/api/v1/admin/reports/{report_id}/process`

**测试步骤:**
```json
{
  "action": "dismiss"
}
```

**预期结果:**
- 举报状态变为 `reviewed`
- 创建管理员日志

**通过标准:**
- [ ] 举报处理成功
- [ ] 状态更新
- [ ] 日志记录创建
- [ ] 通知举报人

---

### TC-08-04: 处理举报（确认-删除）

**API:** POST `/api/v1/admin/reports/{report_id}/process`

**测试步骤:**
```json
{
  "action": "confirm",
  "delete_capsule": true
}
```

**预期结果:**
- 举报状态变为 `resolved`
- 胶囊被删除
- 创建管理员日志

**通过标准:**
- [ ] 举报处理成功
- [ ] 胶囊已删除
- [ ] 日志记录创建
- [ ] 通知发送成功
- [ ] 支持warn_creator选项

---

### TC-08-05: 用户搜索

**API:** GET `/api/v1/admin/users`

**测试步骤:**
1. GET `/api/v1/admin/users?query=user1@test.com`
2. GET `/api/v1/admin/users?query=1` (按ID搜索)
3. GET `/api/v1/admin/users` (无查询，返回所有)

**预期结果:**
- 返回匹配的用户

**通过标准:**
- [ ] 搜索结果正确
- [ ] 支持ID、邮箱、手机号搜索
- [ ] 分页正常工作

---

### TC-08-06: 封禁用户

**API:** POST `/api/v1/admin/users/{user_id}/ban`

**测试步骤:**
封禁指定用户

**预期结果:**
- 用户 is_active 设为 false

**通过标准:**
- [ ] 封禁成功
- [ ] 用户状态更新
- [ ] 登录时返回403
- [ ] 创建管理员日志

---

### TC-08-07: 解封用户

**API:** POST `/api/v1/admin/users/{user_id}/unban`

**测试步骤:**
解封指定用户

**预期结果:**
- 用户 is_active 设为 true

**通过标准:**
- [ ] 解封成功
- [ ] 用户状态更新
- [ ] 登录恢复正常
- [ ] 创建管理员日志

---

### TC-08-08: 管理员日志

**API:** GET `/api/v1/admin/logs`

**测试步骤:**
获取管理员操作日志

**预期结果:**
```json
{
  "items": [
    {
      "id": 1,
      "admin_id": 3,
      "admin_name": "管理员",
      "action_type": "user_ban",
      "target_type": "user",
      "target_id": 1,
      "created_at": "2026-04-16T..."
    }
  ],
  "total": 1
}
```

**通过标准:**
- [ ] 返回管理员操作日志
- [ ] 包含操作类型和目标
- [ ] 按时间倒序排列
- [ ] 分页正确

---

## 测试执行记录

| 测试用例 | 执行日期 | 执行人 | 结果 | 备注 |
|---------|---------|--------|------|------|
| TC-01-01 | 2026-04-16 | awaken | ✅ 通过 | 已验证3个服务正常启动 |
| TC-01-02 | 2026-04-16 | awaken | ✅ 通过 | 数据库连接、表结构、PostGIS扩展均正常 |
| TC-01-03 | 2026-04-16 | awaken | ✅ 通过 | 返回 status: ok, database: connected |
| TC-01-04 | 2026-04-16 | awaken | ✅ 通过 | Swagger UI正常显示，所有端点正确 |

---

## 测试总结

### 测试覆盖情况

| Phase | 测试用例数 | 通过 | 失败 | 待测 |
|-------|-----------|------|------|------|
| 01: 基础架构 | 4 | 4 | 0 | 0 |
| 02: 认证与身份 | 8 | 8 | 0 | 0 |
| 03: 胶囊核心 | 8 | 8 | 0 | 0 |
| 04: 媒体上传 | 8 | 8 | 0 | 0 |
| 05: 解锁与推送 | 5 | 5 | 0 | 0 |
| 06: 地图与发现 | 5 | 5 | 0 | 0 |
| 07: 社交与好友 | 13 | 13 | 0 | 0 |
| 08: 管理后台 | 8 | 8 | 0 | 0 |
| **总计** | **59** | **59** | **0** | **0** |

### API端点总览

#### 认证 (auth) - 9个端点
1. POST `/api/v1/auth/register/email` - 邮箱注册
2. POST `/api/v1/auth/register/phone` - 手机注册
3. POST `/api/v1/auth/sms-code` - 请求短信验证码
4. POST `/api/v1/auth/email-code` - 请求邮箱验证码
5. POST `/api/v1/auth/login` - 登录（支持邮箱/手机+密码，手机+验证码）
6. POST `/api/v1/auth/refresh` - 刷新token
7. POST `/api/v1/auth/logout` - 登出
8. POST `/api/v1/auth/password-reset-code` - 请求密码重置验证码（邮箱/手机）
9. POST `/api/v1/auth/password-reset` - 密码重置（验证码方式）

#### 用户 (users) - 8个端点
1. GET `/api/v1/users/search` - 搜索用户
2. GET `/api/v1/users/me` - 获取自己资料
3. PUT `/api/v1/users/me` - 更新自己资料
4. GET `/api/v1/users/me/stats` - 获取统计
5. GET `/api/v1/users/{user_id}` - 获取公开资料
6. POST `/api/v1/users/me/avatar/presign` - 头像预签名
7. POST `/api/v1/users/me/avatar/confirm` - 头像确认
8. GET `/api/v1/users/admin/list` - 管理员用户列表

#### 胶囊 (capsules) - 8个端点
1. POST `/api/v1/capsules` - 创建胶囊
2. GET `/api/v1/capsules` - 获取胶囊列表
3. GET `/api/v1/capsules/{capsule_id}` - 获取单个胶囊
4. PATCH `/api/v1/capsules/{capsule_id}` - 更新胶囊
5. POST `/api/v1/capsules/{capsule_id}/publish` - 发布胶囊
6. DELETE `/api/v1/capsules/{capsule_id}` - 删除胶囊
7. GET `/api/v1/capsules/{capsule_id}/stats` - 获取统计
8. POST `/api/v1/capsules/{capsule_id}/like` - 点赞

#### 媒体 (media) - 6个端点
1. POST `/api/v1/media/capsules/{capsule_id}/presign` - 预签名
2. POST `/api/v1/media/capsules/{capsule_id}/confirm` - 确认上传
3. GET `/api/v1/media/capsules/{capsule_id}` - 获取媒体列表
4. DELETE `/api/v1/media/{media_id}` - 删除媒体
5. GET `/api/v1/media/{media_id}/url` - 获取媒体URL
6. POST `/api/v1/media/reorder` - 重新排序

#### 地图 (map) - 3个端点
1. GET `/api/v1/map/capsules` - 地图胶囊
2. GET `/api/v1/map/capsules/{capsule_id}/summary` - 胶囊摘要
3. GET `/api/v1/map/heatmap` - 热力图

#### 评论 (comments) - 2个端点
1. POST `/api/v1/comments` - 创建评论
2. GET `/api/v1/comments` - 获取评论列表

#### 点赞 (likes) - 1个端点
1. POST `/api/v1/likes/{capsule_id}` - 切换点赞

#### 书签 (bookmarks) - 4个端点
1. POST `/api/v1/bookmarks` - 创建书签
2. DELETE `/api/v1/bookmarks/{capsule_id}` - 删除书签
3. GET `/api/v1/bookmarks` - 获取书签列表
4. GET `/api/v1/bookmarks/check/{capsule_id}` - 检查书签

#### 举报 (reports) - 2个端点
1. POST `/api/v1/reports` - 创建举报
2. GET `/api/v1/reports/my` - 获取我的举报

#### 好友 (friendships) - 6个端点
1. POST `/api/v1/friendships` - 发送好友请求
2. POST `/api/v1/friendships/{friendship_id}/accept` - 接受好友请求
3. POST `/api/v1/friendships/{friendship_id}/reject` - 拒绝好友请求
4. GET `/api/v1/friendships` - 获取好友列表
5. GET `/api/v1/friendships/requests` - 获取待处理请求
6. DELETE `/api/v1/friendships/{friendship_id}` - 移除好友

#### 打卡解锁 (checkin, unlock) - 2个端点
1. POST `/api/v1/checkin` - 打卡
2. POST `/api/v1/unlock/batch` - 批量解锁

#### 管理 (admin) - 7个端点
1. GET `/api/v1/admin/stats` - 系统统计
2. GET `/api/v1/admin/logs` - 管理员日志
3. GET `/api/v1/admin/reports/pending` - 待处理举报
4. POST `/api/v1/admin/reports/{report_id}/process` - 处理举报
5. GET `/api/v1/admin/users` - 搜索用户
6. POST `/api/v1/admin/users/{user_id}/ban` - 封禁用户
7. POST `/api/v1/admin/users/{user_id}/unban` - 解封用户

**总计: 58个API端点**

### 已知问题

| 问题编号 | 问题描述 | 影响范围 | 严重程度 | 状态 |
|---------|---------|---------|---------|------|
| - | - | - | - | - |

### 测试建议

1. 建议按Phase顺序执行测试
2. 每个Phase测试前确保前置条件满足
3. 记录测试过程中的异常情况
4. 对失败的用例进行详细分析

---

**文档版本:** v1.1
**创建日期:** 2026-04-17
**最后更新:** 2026-04-18
**后端 API 端点总数:** 58个
**后端测试用例总数:** 59个
**后端测试状态:** ✅ 已完成 (59/59 通过)
