# 时光胶囊·校园 - v1.5 测试文档

**Milestone:** v1.5 - 功能验证测试
**目标:** 对v1.0已完成的所有功能进行可行性测试，确保每个功能正常工作
**重点:** 功能正常流程测试，不包含过多错误处理场景
**测试范围:** 后端API + 前端UI完整功能链路

---

## 测试环境准备

### 前置条件
- [ ] 后端服务已启动 (`docker-compose up`)
- [ ] 前端应用已运行 (`npm start`)
- [ ] 数据库已初始化并运行
- [ ] MinIO对象存储服务可用
- [ ] 测试账号已准备（至少2个普通用户，1个管理员）

### 测试账号
| 账号类型 | 邮箱/手机 | 密码 | 角色 | 用途 |
|---------|----------|------|------|------|
| 普通用户1 | user1@test.com | Test1234 | user | 主要测试账号 |
| 普通用户2 | user2@test.com | Test1234 | user | 好友、社交功能测试 |
| 管理员 | admin@test.com | Admin1234 | admin | 管理功能测试 |

### 测试工具
- Postman / curl - API测试
- 前端App - UI/UX测试
- pytest - 后端单元测试
- 浏览器开发者工具 - 网络请求调试

---

## 测试分类总览

### Phase 01: 基础架构
- [ ] 01-01: Docker Compose 环境验证
- [ ] 01-02: 数据库连接验证
- [ ] 01-03: FastAPI健康检查
- [ ] 01-04: API文档访问验证

### Phase 02: 认证与身份
- [ ] 02-01: 邮箱注册与登录
- [ ] 02-02: 手机注册与登录
- [ ] 02-03: JWT会话管理

### Phase 03: 胶囊核心
- [ ] 03-01: 创建胶囊（草稿）
- [ ] 03-02: 发布胶囊
- [ ] 03-03: 查看胶囊
- [ ] 03-04: 编辑胶囊
- [ ] 03-05: 删除胶囊
- [ ] 03-06: 胶囊统计
- [ ] 03-07: 胶囊列表与筛选

### Phase 04: 媒体上传
- [ ] 04-01: 请求上传URL
- [ ] 04-02: 确认上传
- [ ] 04-03: 查看媒体列表
- [ ] 04-04: 删除媒体
- [ ] 04-05: 头像上传

### Phase 05: 解锁与推送
- [ ] 05-01: 时间触发解锁
- [ ] 05-02: 地点触发解锁
- [ ] 05-03: 收藏功能
- [ ] 05-04: 推送通知（模拟）

### Phase 06: 地图与发现
- [ ] 06-01: 地图显示胶囊
- [ ] 06-02: 地图热力图
- [ ] 06-03: 按标签过滤
- [ ] 06-04: 按状态过滤
- [ ] 06-05: 时间轴视图

### Phase 07: 社交与好友
- [ ] 07-01: 点赞功能
- [ ] 07-02: 评论功能
- [ ] 07-03: 举报功能
- [ ] 07-04: 发送好友请求
- [ ] 07-05: 接受好友请求
- [ ] 07-06: 拒绝好友请求
- [ ] 07-07: 移除好友
- [ ] 07-08: 好友列表

### Phase 08: 管理后台
- [ ] 08-01: 系统统计
- [ ] 08-02: 待处理举报
- [ ] 08-03: 处理举报（驳回）
- [ ] 08-04: 处理举报（确认-删除）
- [ ] 08-05: 用户搜索
- [ ] 08-06: 封禁用户
- [ ] 08-07: 解封用户
- [ ] 08-08: 管理员日志

---

## 详细测试用例

## Phase 01: 基础架构

### TC-01-01: Docker Compose 环境验证

**测试步骤:**
1. 在项目根目录执行 `docker-compose up -d`
2. 等待所有服务启动完成
3. 执行 `docker-compose ps` 查看服务状态

**预期结果:**
- 所有服务状态为 `Up` 或 `running`
- 包含以下服务：`backend`, `db`, `minio`, `redis`

**通过标准:**
- [ ] 所有服务正常启动
- [ ] 端口映射正确（backend: 8000, db: 5432, minio: 9000/9001, redis: 6379）
- [ ] 无错误日志输出

---

### TC-01-02: 数据库连接验证

**测试步骤:**
1. 连接到PostgreSQL数据库
2. 执行查询检查表结构

**预期结果:**
- 连接成功
- 包含所有必要的表：users, capsules, media_refs, comments, likes, reports, bookmarks, friendships, admin_logs, device_tokens, capsule_views

**通过标准:**
- [ ] 数据库连接成功
- [ ] 所有表存在且结构正确
- [ ] PostGIS扩展已安装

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
- [ ] 状态码 200
- [ ] 返回正确的健康状态
- [ ] 数据库连接正常

---

### TC-01-04: API文档访问验证

**测试步骤:**
1. 访问 `http://localhost:8000/docs`
2. 检查Swagger UI是否正常显示

**预期结果:**
- Swagger UI页面正常加载
- 显示所有API端点

**通过标准:**
- [ ] Swagger UI可访问
- [ ] 显示所有认证端点
- [ ] 显示所有胶囊端点
- [ ] 显示所有媒体端点
- [ ] 显示所有地图端点
- [ ] 显示所有社交端点
- [ ] 显示所有管理端点

---

## Phase 02: 认证与身份

### TC-02-01: 邮箱注册与登录

**测试步骤:**
1. **注册:**
   - POST `/api/v1/auth/register/email`
   - Body:
     ```json
     {
       "email": "newuser@test.com",
       "password": "Test1234",
       "display_name": "测试用户"
     }
     ```

2. **登录:**
   - POST `/api/v1/auth/login`
   - Body:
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

**测试步骤:**
1. **请求验证码:**
   - POST `/api/v1/auth/sms-code`
   - Body:
     ```json
     {
       "phone": "13900139000"
     }
     ```
   - 记录开发环境打印的验证码

2. **注册:**
   - POST `/api/v1/auth/register/phone`
   - Body:
     ```json
     {
       "phone": "13900139000",
       "verification_code": "123456",
       "display_name": "手机用户"
     }
     ```

3. **登录:**
   - POST `/api/v1/auth/login`
   - Body:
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

**测试步骤:**
1. 使用token访问受保护的端点
   - GET `/api/v1/users/me`
   - Header: `Cookie: access_token=...`

2. **刷新token:**
   - POST `/api/v1/auth/refresh`
   - Header: `Cookie: refresh_token=...`

3. **登出:**
   - POST `/api/v1/auth/logout`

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

**测试步骤:**
1. **请求重置:**
   - POST `/api/v1/auth/password-reset/request`
   - Body:
     ```json
     {
       "email": "user1@test.com"
     }
     ```
   - 记录开发环境打印的重置token

2. **确认重置:**
   - POST `/api/v1/auth/password-reset/confirm`
   - Body:
     ```json
     {
       "token": "...",
       "new_password": "NewPass567"
     }
     ```

**预期结果:**
- 重置请求成功
- 使用新密码可以登录

**通过标准:**
- [ ] 重置请求发送成功
- [ ] 新密码登录成功
- [ ] 旧密码无法登录

---

### TC-02-05: 用户资料管理

**测试步骤:**
1. **查看自己的资料:**
   - GET `/api/v1/users/me`

2. **更新资料:**
   - PUT `/api/v1/users/me`
   - Body:
     ```json
     {
       "display_name": "新昵称",
       "bio": "这是我的简介"
     }
     ```

3. **查看统计:**
   - GET `/api/v1/users/me/stats`

**预期结果:**
- 资料查看成功
- 资料更新成功
- 统计数据正确

**通过标准:**
- [ ] 获取到完整的用户资料
- [ ] 显示昵称和简介可以更新
- [ ] 统计数据包含: capsules_created, capsules_unlocked, capsules_collected

---

## Phase 03: 胶囊核心

### TC-03-01: 创建胶囊（草稿）

**测试步骤:**
1. POST `/api/v1/capsules`
2. Body:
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
- 包含胶囊ID

**通过标准:**
- [ ] 胶囊创建成功
- [ ] 状态为 draft
- [ ] 所有所需字段正确保存
- [ ] 返回胶囊ID

---

### TC-03-02: 发布胶囊

**测试步骤:**
1. 使用创建的胶囊ID
2. POST `/api/v1/capsules/{capsule_id}/publish`

**预期结果:**
- 状态码 200
- 胶囊状态变为 `published`
- 可以被其他用户查看

**通过标准:**
- [ ] 胶囊发布成功
- [ ] 状态变为 published
- [ ] 可以通过列表接口查看到

---

### TC-03-03: 查看胶囊

**测试步骤:**
1. **查看自己的胶囊:**
   - GET `/api/v1/capsules/{capsule_id}`

2. **查看公开胶囊:**
   - 使用另一个账号登录
   - GET `/api/v1/capsules/{capsule_id}`

**预期结果:**
- 自己可以查看
- 公开胶囊可以被其他人查看
- 查看次数增加

**通过标准:**
- [ ] 胶囊内容正确显示
- [ ] 包含所有必要字段
- [ ] views_count 增加

---

### TC-03-04: 编辑胶囊

**测试步骤:**
1. PATCH `/api/v1/capsules/{capsule_id}`
2. Body:
   ```json
   {
     "title": "修改后的标题",
     "content": "修改后的内容"
   }
   ```

**预期结果:**
- 状态码 200
- 胶囊内容更新
- 更新时间戳更新

**通过标准:**
- [ ] 胶囊编辑成功
- [ ] 标题和内容已更新
- [ ] updated_at 时间已更新

---

### TC-03-05: 删除胶囊

**测试步骤:**
1. DELETE `/api/v1/capsules/{capsule_id}`

**预期结果:**
- 状态码 200
- 胶囊被软删除
- 列表中不再显示

**通过标准:**
- [ ] 删除成功
- [ ] is_deleted 标记为 true
- [ ] deleted_at 时间已设置
- [ ] 列表中不再显示

---

### TC-03-06: 胶囊统计

**测试步骤:**
1. GET `/api/v1/capsules/{capsule_id}/stats`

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

---

### TC-03-07: 胶囊列表与筛选

**测试步骤:**
1. **获取所有胶囊:**
   - GET `/api/v1/capsules`

2. **按状态筛选:**
   - GET `/api/v1/capsules?status=published`

3. **按排序获取:**
   - GET `/api/v1/capsules?sort_by=unlock_at`

**预期结果:**
- 返回胶囊列表
- 筛选和排序生效
- 分页正常工作

**通过标准:**
- [ ] 列表返回正确
- [ ] 状态筛选生效
- [ ] 排序正确
- [ ] 分页参数生效

---

## Phase 04: 媒体上传

### TC-04-01: 请求上传URL

**测试步骤:**
1. POST `/api/v1/media/capsules/{capsule_id}/presign`
2. Body:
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

**测试步骤:**
1. 使用 presign URL 上传图片（使用 curl 或 Postman）
2. POST `/api/v1/media/capsules/{capsule_id}/confirm`
3. Body:
   ```json
   {
     "object_key": "capsules/1/abc123.jpg"
   }
   ```

**预期结果:**
- 上传成功
- 确认成功，创建MediaRef记录
- 返回媒体信息

**通过标准:**
- [ ] 图片上传到MinIO成功
- [ ] MediaRef记录创建成功
- [ ] 返回媒体ID和基本信息

---

### TC-04-03: 查看媒体列表

**测试步骤:**
1. GET `/api/v1/media/capsules/{capsule_id}`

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

---

### TC-04-04: 删除媒体

**测试步骤:**
1. DELETE `/api/v1/media/{media_id}`

**预期结果:**
- 状态码 200
- MediaRef记录删除
- MinIO中的文件删除

**通过标准:**
- [ ] 删除成功
- [ ] 数据库记录已删除
- [ ] MinIO文件已删除

---

### TC-04-05: 头像上传

**测试步骤:**
1. POST `/api/v1/avatars/presign`
2. Body:
   ```json
   {
     "filename": "avatar.jpg",
     "content_type": "image/jpeg"
   }
   ```

3. 使用返回的URL上传图片

4. POST `/api/v1/avatars/confirm`
5. Body:
   ```json
   {
     "object_key": "avatars/{user_id}/abc123.jpg"
   }
   ```

**预期结果:**
- 头像上传成功
- 用户头像URL更新

**通过标准:**
- [ ] 获取到上传URL
- [ ] 图片上传成功
- [ ] 用户avatar_url字段更新

---

## Phase 05: 解锁与推送

### TC-05-01: 时间触发解锁

**测试步骤:**
1. 创建一个时间已过（unlock_at < now）的胶囊
2. 等待定时任务执行（或手动触发）
3. 查看胶囊状态

**预期结果:**
- 胶囊状态变为 `unlocked`
- unlocks_count 增加

**通过标准:**
- [ ] 胶囊自动解锁
- [ ] 状态正确更新
- [ ] 统计数据更新

---

### TC-05-02: 地点触发解锁

**测试步骤:**
1. 创建地点触发的胶囊
   ```json
   {
     "unlock_type": "location",
     "latitude": 39.989,
     "longitude": 116.397,
     "geofence_radius": 100
   }
   ```

2. POST `/api/v1/checkin`
3. Body:
   ```json
   {
     "latitude": 39.989,
     "longitude": 116.397
   }
   ```

**预期结果:**
- 检查到在地理围栏内
- 胶囊解锁

**通过标准:**
- [ ] 签到成功
- [ ] 在围栏内的胶囊解锁
- [ ] 返回解锁的胶囊列表

---

### TC-05-03: 收藏功能

**测试步骤:**
1. **收藏胶囊:**
   - POST `/api/v1/bookmarks`
   - Body:
     ```json
     {
       "capsule_id": 1
     }
     ```

2. **查看收藏列表:**
   - GET `/api/v1/bookmarks`

3. **取消收藏:**
   - DELETE `/api/v1/bookmarks/{capsule_id}`

**预期结果:**
- 收藏成功
- 收藏列表正确显示
- 取消收藏成功

**通过标准:**
- [ ] 收藏成功创建
- [ ] 收藏列表包含该胶囊
- [ ] 取消收藏后列表中移除

---

### TC-05-04: 推送通知（模拟）

**测试步骤:**
1. 触发时间解锁
2. 检查推送服务日志

**预期结果:**
- 推送服务被调用
- 通知内容正确

**通过标准:**
- [ ] 推送服务接收通知请求
- [ ] 通知标题和内容正确

---

## Phase 06: 地图与发现

### TC-06-01: 地图显示胶囊

**测试步骤:**
1. GET `/api/v1/map/capsules`
2. Query:
   - sw_lat: 39.98
   - sw_lng: 116.39
   - ne_lat: 39.99
   - ne_lng: 116.40
   - zoom: 15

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

**测试步骤:**
1. GET `/api/v1/map/heatmap`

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

### TC-06-03: 按标签过滤

**测试步骤:**
1. GET `/api/v1/map/capsules?tags=回忆,校园`

**预期结果:**
- 只返回包含指定标签的胶囊

**通过标准:**
- [ ] 标签过滤生效
- [ ] 只返回匹配标签的胶囊

---

### TC-06-04: 按状态过滤

**测试步骤:**
1. GET `/api/v1/map/capsules?status=unlocked`

**预期结果:**
- 只返回已解锁的胶囊

**通过标准:**
- [ ] 状态过滤生效
- [ ] 只返回指定状态的胶囊

---

### TC-06-05: 时间轴视图

**测试步骤:**
1. GET `/api/v1/capsules?sort_by=created_at`

**预期结果:**
- 胶囊按创建时间排序
- 显示时间线

**通过标准:**
- [ ] 时间顺序正确
- [ ] 显示创建时间

---

## Phase 07: 社交与好友

### TC-07-01: 点赞功能

**测试步骤:**
1. POST `/api/v1/capsules/{capsule_id}/like`
2. GET `/api/v1/capsules/{capsule_id}/stats`

**预期结果:**
- 点赞成功
- likes_count 增加

**通过标准:**
- [ ] 点赞成功
- [ ] 统计数据更新
- [ ] 返回新的点赞数

---

### TC-07-02: 评论功能

**测试步骤:**
1. **发表评论:**
   - POST `/api/v1/comments`
   - Body:
     ```json
     {
       "capsule_id": 1,
       "content": "这是一条评论"
     }
     ```

2. **查看评论:**
   - GET `/api/v1/comments?capsule_id=1`

3. **删除评论:**
   - DELETE `/api/v1/comments/{comment_id}`

**预期结果:**
- 评论发表成功
- 评论列表正确显示
- 删除成功

**通过标准:**
- [ ] 评论创建成功
- [ ] 评论列表包含新评论
- [ ] 删除后列表中移除

---

### TC-07-03: 举报功能

**测试步骤:**
1. POST `/api/v1/reports`
2. Body:
   ```json
   {
     "capsule_id": 1,
     "reason": "inappropriate"
   }
   ```

3. GET `/api/v1/reports/my`

**预期结果:**
- 举报创建成功
- 我的举报列表显示

**通过标准:**
- [ ] 举报成功创建
- [ ] 状态为 pending
- [ ] 列表正确显示

---

### TC-07-04: 发送好友请求

**测试步骤:**
1. 使用用户1登录
2. POST `/api/v1/friendships`
3. Body:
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

---

### TC-07-05: 接受好友请求

**测试步骤:**
1. 使用用户2登录
2. GET `/api/v1/friendships/requests` - 查看待处理请求
3. POST `/api/v1/friendships/{friendship_id}/accept`

**预期结果:**
- 状态变为 `accepted`
- 双方成为好友

**通过标准:**
- [ ] 请求接受成功
- [ ] 状态变为 accepted
- [ ] 好友关系建立

---

### TC-07-06: 拒绝好友请求

**测试步骤:**
1. 使用用户2登录
2. POST `/api/v1/friendships/{friendship_id}/reject`

**预期结果:**
- 状态变为 `rejected`

**通过标准:**
- [ ] 请求拒绝成功
- [ ] 状态变为 rejected

---

### TC-07-07: 移除好友

**测试步骤:**
1. 使用用户1登录
2. DELETE `/api/v1/friendships/{friendship_id}`

**预期结果:**
- 好友关系移除

**通过标准:**
- [ ] 好友移除成功
- [ ] 关系记录删除

---

### TC-07-08: 好友列表

**测试步骤:**
1. GET `/api/v1/friendships`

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

---

### TC-07-09: 好友可见胶囊

**测试步骤:**
1. 用户1创建好友可见胶囊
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

**测试步骤:**
1. 使用管理员账号登录
2. GET `/api/v1/admin/stats`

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

**测试步骤:**
1. GET `/api/v1/admin/reports/pending`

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

**测试步骤:**
1. POST `/api/v1/admin/reports/{report_id}/process`
2. Body:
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

---

### TC-08-04: 处理举报（确认-删除）

**测试步骤:**
1. POST `/api/v1/admin/reports/{report_id}/process`
2. Body:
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
- 举报人收到通知

**通过标准:**
- [ ] 举报处理成功
- [ ] 胶囊已删除
- [ ] 日志记录创建
- [ ] 通知发送成功

---

### TC-08-05: 用户搜索

**测试步骤:**
1. GET `/api/v1/admin/users?query=user1@test.com`
2. GET `/api/v1/admin/users?query=1` (按ID搜索)
3. GET `/api/v1/admin/users` (无查询，返回所有)

**预期结果:**
- 返回匹配的用户
- 支持ID、邮箱、手机号搜索

**通过标准:**
- [ ] 搜索结果正确
- [ ] 支持多种搜索方式
- [ ] 分页正常工作

---

### TC-08-06: 封禁用户

**测试步骤:**
1. POST `/api/v1/admin/users/{user_id}/ban`

**预期结果:**
- 用户 is_active 设为 false
- 用户无法登录

**通过标准:**
- [ ] 封禁成功
- [ ] 用户状态更新
- [ ] 登录时返回403

---

### TC-08-07: 解封用户

**测试步骤:**
1. POST `/api/v1/admin/users/{user_id}/unban`

**预期结果:**
- 用户 is_active 设为 true
- 用户可以登录

**通过标准:**
- [ ] 解封成功
- [ ] 用户状态更新
- [ ] 登录恢复正常

---

### TC-08-08: 管理员日志

**测试步骤:**
1. GET `/api/v1/admin/logs`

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

---

## 前端UI测试用例

### F-01: 登录页面

**测试步骤:**
1. 打开登录页面
2. 输入邮箱和密码
3. 点击登录按钮

**预期结果:**
- 登录成功
- 跳转到主页

**通过标准:**
- [ ] 登录表单正常显示
- [ ] 登录成功后跳转
- [ ] 错误提示正确

---

### F-02: 注册页面

**测试步骤:**
1. 打开注册页面
2. 输入邮箱、密码、昵称
3. 点击注册按钮

**预期结果:**
- 注册成功
- 跳转到主页

**通过标准:**
- [ ] 注册表单正常显示
- [ ] 密码强度验证
- [ ] 注册成功后跳转

---

### F-03: 地图页面

**测试步骤:**
1. 打开地图页面
2. 查看胶囊图钉
3. 点击图钉查看胶囊摘要

**预期结果:**
- 地图正常加载
- 图钉显示正确
- 摘要信息正确

**通过标准:**
- [ ] 地图加载成功
- [ ] 图钉位置正确
- [ ] 点击图钉显示详情

---

### F-04: 创建胶囊页面

**测试步骤:**
1. 打开创建胶囊页面
2. 填写标题、内容
3. 选择可见性、解锁方式
4. 点击发布

**预期结果:**
- 胶囊创建成功
- 返回地图页面

**通过标准:**
- [ ] 表单正常显示
- [ ] 表单验证正确
- [ ] 创建成功后跳转

---

### F-05: 时间线页面

**测试步骤:**
1. 打开时间线页面
2. 查看胶囊列表
3. 点击胶囊查看详情

**预期结果:**
- 胶囊按时间排序
- 详情正确显示

**通过标准:**
- [ ] 时间线显示正确
- [ ] 胶囊状态标识正确
- [ ] 点击可查看详情

---

### F-06: 好友页面

**测试步骤:**
1. 打开好友页面
2. 查看好友列表
3. 查看待处理请求

**预期结果:**
- 好友列表正确显示
- 请求列表正确显示

**通过标准:**
- [ ] 好友列表正常
- [ ] 可以接受/拒绝请求
- [ ] 可以移除好友

---

### F-07: 个人资料页面

**测试步骤:**
1. 打开个人资料页面
2. 查看统计信息
3. 编辑资料

**预期结果:**
- 统计信息正确
- 编辑功能正常

**通过标准:**
- [ ] 统计数据显示正确
- [ ] 资料编辑成功
- [ ] 头像上传成功

---

### F-08: 管理后台页面

**测试步骤:**
1. 使用管理员账号登录
2. 打开管理后台
3. 查看统计、举报、用户管理

**预期结果:**
- 管理后台正常显示
- 功能可以正常使用

**通过标准:**
- [ ] 权限验证正确
- [ ] 统计数据正确
- [ ] 举报处理正常
- [ ] 用户管理正常

---

## 测试执行记录

| 测试用例 | 执行日期 | 执行人 | 结果 | 备注 |
|---------|---------|--------|------|------|
| TC-01-01 | | | ☐ | |
| TC-01-02 | | | ☐ | |
| ... | | | ☐ | |

---

## 测试总结

### 测试覆盖情况

| Phase | 测试用例数 | 通过 | 失败 | 待测 |
|-------|-----------|------|------|------|
| 01: 基础架构 | 4 | 0 | 0 | 4 |
| 02: 认证与身份 | 5 | 0 | 0 | 5 |
| 03: 胶囊核心 | 7 | 0 | 0 | 7 |
| 04: 媒体上传 | 5 | 0 | 0 | 5 |
| 05: 解锁与推送 | 4 | 0 | 0 | 4 |
| 06: 地图与发现 | 5 | 0 | 0 | 5 |
| 07: 社交与好友 | 9 | 0 | 0 | 9 |
| 08: 管理后台 | 8 | 0 | 0 | 8 |
| 前端UI | 8 | 0 | 0 | 8 |
| **总计** | **55** | **0** | **0** | **55** |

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

**文档版本:** v1.0
**创建日期:** 2026-04-16
**最后更新:** 2026-04-16
