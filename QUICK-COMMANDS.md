# 快捷指令

## Docker 容器操作

### 进入 PostgreSQL 数据库

```bash
# 进入交互模式
psql -U postgres -d timecapsule
```

### Docker Compose 操作

```bash
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
docker-compose logs -f db

# 重启容器
docker restart backend-db-1
```

---

## PostgreSQL 查询

```sql
-- 查看所有用户
SELECT id,email,phone,display_name,avatar_url,role,is_active,locked_until,bio,capsules_created,capsules_unlocked,capsules_collected FROM users;
-- 查看所有胶囊
SELECT id,title,unlock_type,unlock_at,visibility,status,creator_id,views_count,likes_count,unlocks_count,tags FROM capsules;
```

### psql 元命令

```bash
# 列出所有表
\dt

# 查看表结构
\d users
\d capsules

# 退出 psql
\q
```
