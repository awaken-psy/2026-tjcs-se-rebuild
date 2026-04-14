---
phase: 05-unlock-push
plan: 01
status: completed
completed_at: 2026-04-14T09:10:00+08:00
key_files:
  created:
    - backend/app/models/bookmark.py
    - backend/app/schemas/bookmark.py
    - backend/alembic/versions/c9ce0df44f99_create_bookmarks_table.py
  modified:
    - backend/app/models/user.py
    - backend/app/models/capsule.py
    - backend/app/models/__init__.py
commits:
  - 4082012: feat(05-01): create Bookmark model, schemas, and relationships
  - 9c51d39: feat(05-01): add Alembic migration for bookmarks table
---

## Summary

Plan 05-01 创建了收藏关系的数据库层,为解锁推送通知提供数据支持。

### Task 1: Bookmark 模型和 schemas (`4082012`)

- `backend/app/models/bookmark.py` — Bookmark SQLAlchemy 模型,包含 `UniqueConstraint(user_id, capsule_id)` 和 CASCADE 外键
- `backend/app/schemas/bookmark.py` — `BookmarkCreate` 和 `BookmarkResponse` Pydantic schemas
- 更新 `User` 和 `Capsule` 模型,添加 `bookmarks` 关系 (cascade delete-orphan, lazy selectin)
- 从 `models/__init__.py` 导出 Bookmark

### Task 2: Alembic 迁移 (`9c51d39`)

- `backend/alembic/versions/c9ce0df44f99_create_bookmarks_table.py` — 清洁迁移脚本
- 成功应用到 PostgreSQL — `c9ce0df44f99 (head)` 确认

## Self-Check

- [x] Bookmark 模型存在于 `backend/app/models/bookmark.py`
- [x] Bookmark relationship 已添加到 User 和 Capsule 模型
- [x] Pydantic schemas 已创建于 `backend/app/schemas/bookmark.py`
- [x] Alembic 迁移脚本已生成并执行
- [x] 数据库中存在 bookmarks 表,包含正确字段和约束
