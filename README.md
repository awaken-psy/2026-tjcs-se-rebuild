# 时光胶囊·校园

> 基于地理位置与时间的校园记忆应用 —— 在校园的每个角落留下胶囊，等待未来的某天被打开。

同济大学软件工程课程项目

## 功能概览

| 模块 | 说明 |
|------|------|
| 🗺️ 地图发现 | 基于高德地图浏览附近胶囊，热力图展示胶囊密度，动态标签筛选 |
| 📦 时光胶囊 | 创建/编辑/删除胶囊，支持公开、好友可见、私密三种可见性 |
| 🔒 多方式解锁 | 时间解锁、位置解锁、立即解锁三种方式 |
| ❤️ 社交互动 | 点赞、评论（含嵌套回复）、收藏 |
| 👥 好友系统 | 搜索添加/接受拒绝好友请求，查看好友胶囊列表 |
| 📸 多媒体 | 支持上传图片作为胶囊附件，MinIO 对象存储 |
| 📍 签到解锁 | 基于地理位置的签到功能，到达胶囊范围内可解锁 |
| 🛡️ 举报 | 举报不当内容（5种预设原因），管理员审核处理 |
| 🛠️ 管理后台 | 用户管理、举报审核、数据统计 |
| ⏱️ 请求限流 | SlowAPI 全局限流，敏感接口（登录/注册/验证码）更严格限制 |

## 技术栈

### 后端

- **框架**: FastAPI (Python 3.12+)
- **数据库**: PostgreSQL 15 + PostGIS（地理位置支持）
- **对象存储**: MinIO（S3 兼容）
- **ORM**: SQLAlchemy 2.0 (async)
- **认证**: JWT (access + refresh token) + bcrypt
- **API 限流**: SlowAPI（全局 60/min，登录 10/min，注册 5/min，验证码 3/min）
- **定时任务**: APScheduler（热力图预计算、定时解锁检查、草稿清理）
- **短信/邮件**: 阿里云短信 + QQ SMTP

### 前端

- **框架**: React Native + Expo 54
- **导航**: Expo Router (文件路由)
- **地图**: react-native-amap3d（高德地图）
- **状态管理**: Zustand
- **UI 组件**: React Native Paper
- **网络**: Axios（含 JWT 自动刷新）

### 基础设施

- **容器化**: Docker Compose
- **数据库迁移**: Alembic

## 项目结构

```
├── backend/                  # 后端服务
│   ├── app/
│   │   ├── api/v1/          # API 端点（auth/capsules/map/friendships/comments/likes/...）
│   │   ├── models/          # SQLAlchemy 数据模型（12 个表）
│   │   ├── schemas/         # Pydantic 请求/响应模式
│   │   ├── services/        # 业务逻辑层
│   │   ├── rate_limit.py    # API 限流配置
│   │   └── main.py          # FastAPI 应用入口
│   ├── alembic/             # 数据库迁移脚本
│   ├── tests/               # 后端测试
│   └── Dockerfile
├── frontend/                 # 前端应用
│   ├── app/                 # Expo Router 页面
│   │   ├── (auth)/          # 登录、注册、找回密码
│   │   ├── (tabs)/          # 地图、胶囊时间线、好友、个人中心、设置
│   │   ├── (admin)/         # 管理后台
│   │   ├── capsule/[id].tsx # 胶囊详情
│   │   ├── user-capsules/   # 查看他人胶囊
│   │   └── create-capsule.tsx
│   └── src/
│       ├── api/             # API 客户端
│       ├── components/      # 可复用组件
│       ├── stores/          # Zustand 状态管理
│       └── types/           # TypeScript 类型定义
└── docker-compose.yml       # 容器编排
```

## 快速开始

### 环境要求

- Docker & Docker Compose
- Node.js 18+
- Android 真机（高德地图原生模块不支持 Expo Go，需使用开发客户端）

### 1. 启动后端服务

```bash
docker compose up -d
```

这将启动：
- PostgreSQL + PostGIS（端口 5432）
- MinIO 对象存储（端口 9000 / 控制台 9001）
- FastAPI 服务（端口 8000）

API 文档：`http://localhost:8000/docs`

### 2. 初始化数据库

```bash
docker compose exec api alembic upgrade head
```

### 3. 启动前端

```bash
cd frontend
npm install
npm start
```

### 4. 连接真机

```bash
# ADB 端口转发
adb reverse tcp:8081 tcp:8081  # Metro
adb reverse tcp:8000 tcp:8000  # API
adb reverse tcp:9000 tcp:9000  # MinIO
```

扫描终端二维码，使用 Expo 开发客户端打开。

### 5. 构建 APK

```bash
cd frontend
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
npx expo prebuild --platform android --clean
cd android && ./gradlew assembleRelease
# APK 输出: android/app/build/outputs/apk/release/app-release.apk
```

## API 概览

| 模块 | 端点数 | 路径前缀 |
|------|--------|----------|
| 认证 | 9 | `/auth` |
| 胶囊 | 9 | `/capsules` |
| 用户 | 6 | `/users` |
| 管理后台 | 7 | `/admin` |
| 媒体 | 6 | `/media` |
| 地图 | 4 | `/map` |
| 好友 | 6 | `/friendships` |
| 书签 | 4 | `/bookmarks` |
| 其他 | 10 | 签到、评论、点赞、举报、头像、健康检查 |

## 测试

### 后端测试

```bash
cd backend
pytest
```

### 手动 E2E 测试

完整 E2E 测试用例（81 个）见 `.planning/MANUAL-E2E-TESTING.md`，覆盖认证、胶囊 CRUD、地图、解锁、社交、好友、媒体、管理、边界场景。

## 许可

本项目为同济大学软件工程课程作业，仅供学习交流使用。
