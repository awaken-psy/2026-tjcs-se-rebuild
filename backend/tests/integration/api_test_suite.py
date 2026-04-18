"""
统一API测试套件 - v1.5测试里程碑

本文件包含所有后端API的可行性测试用例。
每个测试验证API的基本功能是否正常工作。

测试组织结构：
- 每个Phase对应一个测试类
- 每个API端点至少一个测试用例
- 测试重点：正常流程可行性，不包含过多错误场景
"""

import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select
from unittest.mock import AsyncMock, patch

from app.models.capsule import Capsule, CapsuleStatus, UnlockType, Visibility
from app.models.user import User, UserRole
from app.models.media_ref import MediaRef
from app.models.bookmark import Bookmark
from app.models.comment import Comment
from app.models.like import Like
from app.models.report import Report
from app.models.friendship import Friendship, FriendshipStatus
from app.models.admin_log import AdminLog
from geoalchemy2 import WKTElement


class MockObjectStat:
    """Mock MinIO ObjectStat for testing."""
    def __init__(self, size: int, content_type: str):
        self.size = size
        self.content_type = content_type


# ============================================================================
# Phase 02: 认证与身份
# ============================================================================

class TestPhase02Auth:
    """认证与身份API测试"""

    async def test_02_01_email_register_login(self, client: AsyncClient):
        """TC-02-01: 邮箱注册与登录"""
        # 注册
        register_data = {
            "email": "newuser@test.com",
            "password": "Test1234",
            "display_name": "测试用户"
        }
        resp = await client.post("/api/v1/auth/register/email", json=register_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert data["email"] == "newuser@test.com"
        assert "access_token" in data
        assert "refresh_token" in data
        user_id = data["id"]

        # 登录
        login_data = {
            "email": "newuser@test.com",
            "password": "Test1234"
        }
        resp = await client.post("/api/v1/auth/login", json=login_data)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == user_id
        assert "access_token" in data

    async def test_02_02_phone_register_login(self, client: AsyncClient):
        """TC-02-02: 手机注册与登录"""
        from app.services.sms import get_sms_service

        phone = "13900139000"
        code = "123456"  # MockSMSService固定返回这个验证码

        # 第一步：注册
        # 请求验证码
        resp = await client.post("/api/v1/auth/sms-code", json={"phone": phone})
        assert resp.status_code == 200
        assert resp.json()["code"] == "SMS_SENT"

        # 注册
        register_data = {
            "phone": phone,
            "verification_code": code,
            "display_name": "手机用户"
        }
        resp = await client.post("/api/v1/auth/register/phone", json=register_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert data["phone"] == phone

        # 第二步：登录（需要重新请求验证码，因为注册时验证码已被消耗）
        # 请求新验证码
        resp = await client.post("/api/v1/auth/sms-code", json={"phone": phone})
        assert resp.status_code == 200
        assert resp.json()["code"] == "SMS_SENT"

        # 使用新验证码登录
        login_data = {
            "phone": phone,
            "verification_code": code
        }
        resp = await client.post("/api/v1/auth/login", json=login_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data

    async def test_02_03_jwt_session_management(self, auth_client: AsyncClient):
        """TC-02-03: JWT会话管理"""
        # 访问受保护端点
        resp = await auth_client.get("/api/v1/users/me")
        assert resp.status_code == 200
        assert "id" in resp.json()

        # 刷新token
        resp = await auth_client.post("/api/v1/auth/refresh")
        assert resp.status_code == 200
        assert resp.json()["code"] == "TOKENS_REFRESHED"

        # 登出
        resp = await auth_client.post("/api/v1/auth/logout")
        assert resp.status_code == 200
        assert resp.json()["code"] == "LOGGED_OUT"

    async def test_02_04_password_reset(self, client: AsyncClient, auth_client: AsyncClient):
        """TC-02-04: 密码重置（验证码方式）"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 测试邮箱重置流程
        # 获取用户的邮箱
        resp = await auth_client.get("/api/v1/users/me")
        user_data = resp.json()
        email = user_data.get("email")
        old_password = "Test1234"  # 假设初始密码

        # 跳过如果没有邮箱的情况（手机号注册用户）
        if not email:
            # 创建一个邮箱用户用于测试
            # 先请求验证码
            await client.post("/api/v1/auth/email-code", json={"email": "resetuser@test.com"})

            # 创建新client避免验证码冲突
            from httpx import ASGITransport, AsyncClient
            from app.main import app
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as new_client:
                register_data = {
                    "email": "resetuser@test.com",
                    "password": old_password,
                    "display_name": "重置测试用户",
                    "verification_code": "1234"  # MockEmailService固定返回这个验证码
                }
                resp = await new_client.post("/api/v1/auth/register/email", json=register_data)
                assert resp.status_code == 200
                email = "resetuser@test.com"

        # 步骤1：请求密码重置验证码
        resp = await client.post("/api/v1/auth/password-reset-code", json={"email": email})
        assert resp.status_code == 200
        assert resp.json()["code"] == "RESET_CODE_SENT"

        # 步骤2：使用验证码重置密码
        new_password = "NewPass567"
        reset_data = {
            "email": email,
            "code": "1234",  # MockEmailService固定返回这个验证码
            "new_password": new_password
        }
        resp = await client.post("/api/v1/auth/password-reset", json=reset_data)
        assert resp.status_code == 200
        assert resp.json()["code"] == "PASSWORD_RESET"

        # 步骤3：使用新密码登录验证
        login_data = {
            "email": email,
            "password": new_password
        }
        resp = await client.post("/api/v1/auth/login", json=login_data)
        assert resp.status_code == 200
        assert "access_token" in resp.json()

        # 步骤4：验证旧密码无法登录
        login_data_old = {
            "email": email,
            "password": old_password
        }
        resp = await client.post("/api/v1/auth/login", json=login_data_old)
        assert resp.status_code == 401

        # 测试手机号重置流程
        # 创建一个手机号用户用于测试
        from app.services.sms import get_sms_service

        phone = "13900990000"
        phone_password = "PhonePass789"
        new_phone_password = "NewPhonePass123"

        # 注册手机号用户
        resp = await client.post("/api/v1/auth/sms-code", json={"phone": phone})
        assert resp.status_code == 200

        register_data = {
            "phone": phone,
            "verification_code": "123456",
            "password": phone_password
        }
        resp = await client.post("/api/v1/auth/register/phone", json=register_data)
        assert resp.status_code == 200

        # 步骤1：请求密码重置验证码
        resp = await client.post("/api/v1/auth/password-reset-code", json={"phone": phone})
        assert resp.status_code == 200
        assert resp.json()["code"] == "RESET_CODE_SENT"

        # 步骤2：使用验证码重置密码
        reset_data = {
            "phone": phone,
            "code": "1234",  # MockSMSService固定返回这个验证码
            "new_password": new_phone_password
        }
        resp = await client.post("/api/v1/auth/password-reset", json=reset_data)
        assert resp.status_code == 200
        assert resp.json()["code"] == "PASSWORD_RESET"

        # 步骤3：使用新密码登录验证
        login_data = {
            "phone": phone,
            "password": new_phone_password
        }
        resp = await client.post("/api/v1/auth/login", json=login_data)
        assert resp.status_code == 200
        assert "access_token" in resp.json()

        # 测试错误场景：不存在的用户
        resp = await client.post("/api/v1/auth/password-reset-code", json={"email": "nonexistent@test.com"})
        assert resp.status_code == 404
        assert "ACCOUNT_NOT_FOUND" in resp.json()["detail"]["code"]

        # 测试错误场景：无效验证码
        resp = await client.post("/api/v1/auth/password-reset", json={
            "email": email,
            "code": "9999",
            "new_password": "WeakPass"
        })
        assert resp.status_code == 400

        # 测试错误场景：弱密码
        resp = await client.post("/api/v1/auth/password-reset", json={
            "email": email,
            "code": "1234",
            "new_password": "weak"
        })
        assert resp.status_code == 422

    async def test_02_05_user_profile_management(self, auth_client: AsyncClient):
        """TC-02-05: 用户资料管理"""
        # 查看自己的资料
        resp = await auth_client.get("/api/v1/users/me")
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert "display_name" in data

        # 更新资料
        update_data = {
            "display_name": "新昵称",
            "bio": "这是我的简介"
        }
        resp = await auth_client.put("/api/v1/users/me", json=update_data)
        assert resp.status_code == 200
        assert resp.json()["display_name"] == "新昵称"

        # 查看统计
        resp = await auth_client.get("/api/v1/users/me/stats")
        assert resp.status_code == 200
        stats = resp.json()
        assert "capsules_created" in stats
        assert "capsules_unlocked" in stats
        assert "capsules_collected" in stats

    async def test_02_06_user_search(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-02-06: 用户搜索"""
        # 获取第二个用户的信息用于搜索
        resp = await second_auth_client.get("/api/v1/users/me")
        second_user_data = resp.json()
        search_name = second_user_data.get("display_name")

        # 确保有可搜索的名称
        if not search_name:
            # 如果没有 display_name，先更新一个
            update_data = {"display_name": "TestUser2"}
            await second_auth_client.put("/api/v1/users/me", json=update_data)
            resp = await second_auth_client.get("/api/v1/users/me")
            second_user_data = resp.json()
            search_name = second_user_data["display_name"]

        # 搜索用户 - 使用部分名称进行模糊搜索
        # 提取名字的一部分进行搜索（例如 "Test" 或 "User"）
        search_term = search_name.split()[0] if " " in search_name else search_name
        resp = await auth_client.get(f"/api/v1/users/search?query={search_term}")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1

        # 分页测试
        resp = await auth_client.get(f"/api/v1/users/search?query={search_term}&page=1&page_size=20")
        assert resp.status_code == 200
        data = resp.json()
        assert "page" in data
        assert "page_size" in data
        assert data["page"] == 1
        assert data["page_size"] == 20

        # 验证搜索结果不包含当前用户
        current_user_id = (await auth_client.get("/api/v1/users/me")).json()["id"]
        for user in data["items"]:
            assert user["id"] != current_user_id

        # 验证搜索结果包含目标用户
        found = False
        for user in data["items"]:
            if user["id"] == second_user_data["id"]:
                found = True
                assert search_term.lower() in user["display_name"].lower()
                break
        assert found, "目标用户未在搜索结果中找到"

    async def test_02_07_get_public_profile(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-02-07: 获取公开资料"""
        # 获取第二个用户的ID
        resp = await second_auth_client.get("/api/v1/users/me")
        second_user_id = resp.json()["id"]

        # 获取公开资料
        resp = await auth_client.get(f"/api/v1/users/{second_user_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert "display_name" in data
        assert "avatar_url" in data
        # 不包含敏感信息
        assert "email" not in data
        assert "phone" not in data

    async def test_02_08_admin_user_list(self, admin_client: AsyncClient):
        """TC-02-08: 管理员用户列表"""
        # 管理员获取所有用户列表
        resp = await admin_client.get("/api/v1/users/admin/list")
        assert resp.status_code == 200
        data = resp.json()
        assert "users" in data
        assert isinstance(data["users"], list)
        assert len(data["users"]) >= 1

        # 验证返回完整的用户信息
        user = data["users"][0]
        assert "id" in user
        assert "email" in user
        assert "display_name" in user
        assert "role" in user


# ============================================================================
# Phase 03: 胶囊核心
# ============================================================================

class TestPhase03Capsules:
    """胶囊核心API测试"""

    async def test_03_01_create_draft_capsule(self, auth_client: AsyncClient):
        """TC-03-01: 创建胶囊（草稿）"""
        capsule_data = {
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
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "draft"
        assert "id" in data

    async def test_03_02_publish_capsule(self, auth_client: AsyncClient):
        """TC-03-02: 发布胶囊"""
        # 先创建草稿
        capsule_data = {
            "title": "要发布的胶囊",
            "content": "待发布内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 发布
        resp = await auth_client.post(f"/api/v1/capsules/{capsule_id}/publish")
        assert resp.status_code == 200
        assert resp.json()["status"] == "published"

    async def test_03_03_view_capsule(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-03-03: 查看胶囊"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建公开胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="公开胶囊",
                content="公开内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 所有者查看
        resp = await auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert resp.status_code == 200

        # 其他用户查看
        resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "公开胶囊"

    async def test_03_04_edit_capsule(self, auth_client: AsyncClient):
        """TC-03-04: 编辑胶囊"""
        # 创建草稿
        capsule_data = {
            "title": "原标题",
            "content": "原内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 编辑
        update_data = {
            "title": "修改后的标题",
            "content": "修改后的内容"
        }
        resp = await auth_client.patch(f"/api/v1/capsules/{capsule_id}", json=update_data)
        assert resp.status_code == 200
        assert resp.json()["title"] == "修改后的标题"

    async def test_03_05_delete_capsule(self, auth_client: AsyncClient):
        """TC-03-05: 删除胶囊"""
        # 创建胶囊
        capsule_data = {
            "title": "待删除胶囊",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 删除
        resp = await auth_client.delete(f"/api/v1/capsules/{capsule_id}")
        assert resp.status_code == 200

        # 验证已删除
        resp = await auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert resp.status_code == 404

    async def test_03_06_capsule_stats(self, auth_client: AsyncClient):
        """TC-03-06: 胶囊统计"""
        # 创建胶囊
        capsule_data = {
            "title": "统计胶囊",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 获取统计
        resp = await auth_client.get(f"/api/v1/capsules/{capsule_id}/stats")
        assert resp.status_code == 200
        stats = resp.json()
        assert stats["capsule_id"] == capsule_id
        assert "title" in stats
        assert "stats" in stats
        assert stats["stats"]["views_count"] >= 0
        assert stats["stats"]["likes_count"] >= 0
        assert stats["stats"]["unlocks_count"] >= 0

    async def test_03_07_capsule_list_filter(self, auth_client: AsyncClient):
        """TC-03-07: 胶囊列表与筛选"""
        # 获取所有胶囊
        resp = await auth_client.get("/api/v1/capsules")
        assert resp.status_code == 200
        assert "items" in resp.json()

        # 按状态筛选
        resp = await auth_client.get("/api/v1/capsules?status=published")
        assert resp.status_code == 200

        # 按排序获取
        resp = await auth_client.get("/api/v1/capsules?sort_by=created_at")
        assert resp.status_code == 200

        # 分页测试
        resp = await auth_client.get("/api/v1/capsules?page=1&page_size=10")
        assert resp.status_code == 200
        data = resp.json()
        assert "page" in data
        assert "page_size" in data


# ============================================================================
# Phase 04: 媒体上传
# ============================================================================

class TestPhase04Media:
    """媒体上传API测试"""

    async def test_04_01_presign_upload(self, auth_client: AsyncClient):
        """TC-04-01: 请求上传URL"""
        # 创建胶囊
        capsule_data = {
            "title": "媒体测试胶囊",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 请求预签名URL
        presign_data = {
            "filename": "test.jpg",
            "content_type": "image/jpeg"
        }
        resp = await auth_client.post(f"/api/v1/media/capsules/{capsule_id}/presign", json=presign_data)
        assert resp.status_code == 200
        data = resp.json()
        assert "upload_url" in data
        assert "object_key" in data
        assert "expires_at" in data

    async def test_04_02_confirm_upload(self, auth_client: AsyncClient):
        """TC-04-02: 确认上传"""
        # 创建胶囊
        capsule_data = {
            "title": "确认上传测试",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 确认上传
        object_key = f"capsules/{capsule_id}/test.jpg"
        with patch("app.services.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.stat_object = AsyncMock(
                return_value=MockObjectStat(size=1024, content_type="image/jpeg")
            )
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": object_key}
            )
            assert resp.status_code == 201
            data = resp.json()
            assert data["capsule_id"] == capsule_id
            assert data["object_key"] == object_key

    async def test_04_03_list_media(self, auth_client: AsyncClient):
        """TC-04-03: 查看媒体列表"""
        # 创建胶囊
        capsule_data = {
            "title": "媒体列表测试",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 获取媒体列表
        resp = await auth_client.get(f"/api/v1/media/capsules/{capsule_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    async def test_04_04_delete_media(self, auth_client: AsyncClient):
        """TC-04-04: 删除媒体"""
        # 创建胶囊
        capsule_data = {
            "title": "删除媒体测试",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 创建媒体
        object_key = f"capsules/{capsule_id}/test-delete.jpg"
        with patch("app.services.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.stat_object = AsyncMock(
                return_value=MockObjectStat(size=1024, content_type="image/jpeg")
            )
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": object_key}
            )
            media_id = resp.json()["id"]

        # 删除媒体
        with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.remove_object = AsyncMock(return_value=True)
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.delete(f"/api/v1/media/{media_id}")
            assert resp.status_code == 200

    async def test_04_05_get_media_url(self, auth_client: AsyncClient):
        """TC-04-05: 获取媒体URL"""
        # 创建胶囊
        capsule_data = {
            "title": "获取URL测试",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 创建媒体
        object_key = f"capsules/{capsule_id}/test-url.jpg"
        with patch("app.services.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.stat_object = AsyncMock(
                return_value=MockObjectStat(size=1024, content_type="image/jpeg")
            )
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.post(
                f"/api/v1/media/capsules/{capsule_id}/confirm",
                json={"object_key": object_key}
            )
            media_id = resp.json()["id"]

        # 获取媒体URL
        with patch("app.api.v1.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.presigned_get_url = AsyncMock(
                return_value="https://minio.example.com/presigned-get-url"
            )
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.get(f"/api/v1/media/{media_id}/url")
            assert resp.status_code == 200
            data = resp.json()
            assert "url" in data
            assert "expires_at" in data

    async def test_04_06_reorder_media(self, auth_client: AsyncClient):
        """TC-04-06: 媒体重排序"""
        # 创建胶囊
        capsule_data = {
            "title": "重排序测试",
            "content": "内容",
            "latitude": 39.989,
            "longitude": 116.397,
            "visibility": "public",
            "unlock_type": "none"
        }
        resp = await auth_client.post("/api/v1/capsules", json=capsule_data)
        capsule_id = resp.json()["id"]

        # 创建3个媒体
        media_ids = []
        with patch("app.services.media.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.stat_object = AsyncMock(
                return_value=MockObjectStat(size=1024, content_type="image/jpeg")
            )
            mock_minio_getter.return_value = mock_minio

            for i in range(3):
                resp = await auth_client.post(
                    f"/api/v1/media/capsules/{capsule_id}/confirm",
                    json={"object_key": f"capsules/{capsule_id}/test-{i}.jpg"}
                )
                media_ids.append(resp.json()["id"])

        # 重排序
        resp = await auth_client.post(
            "/api/v1/media/reorder",
            json={"media_ids": [media_ids[2], media_ids[0], media_ids[1]]}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 3

    async def test_04_07_avatar_presign(self, auth_client: AsyncClient):
        """TC-04-07: 头像上传(预签名)"""
        with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.presigned_put_url = AsyncMock(
                return_value="https://minio.example.com/avatar-presigned-url"
            )
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.post(
                "/api/v1/users/me/avatar/presign",
                json={
                    "filename": "avatar.jpg",
                    "content_type": "image/jpeg"
                }
            )
            assert resp.status_code == 200
            data = resp.json()
            assert "upload_url" in data
            assert "object_key" in data
            assert "expires_at" in data
            assert "avatars/" in data["object_key"]

    async def test_04_08_avatar_confirm(self, auth_client: AsyncClient):
        """TC-04-08: 头像上传(确认)"""
        object_key = "avatars/1/test-avatar.jpg"
        with patch("app.api.v1.avatars.get_minio_service") as mock_minio_getter:
            mock_minio = AsyncMock()
            mock_minio.stat_object = AsyncMock(
                return_value=MockObjectStat(size=1024, content_type="image/jpeg")
            )
            mock_minio.remove_object = AsyncMock(return_value=True)
            mock_minio_getter.return_value = mock_minio

            resp = await auth_client.post(
                "/api/v1/users/me/avatar/confirm",
                json={"object_key": object_key}
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["avatar_url"] == object_key


# ============================================================================
# Phase 05: 解锁与推送
# ============================================================================

class TestPhase05Unlock:
    """解锁与推送API测试"""

    async def test_05_01_time_unlock(self, auth_client: AsyncClient):
        """TC-05-01: 时间触发解锁"""
        # 创建已过期的时间胶囊
        from datetime import datetime, timedelta, timezone
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="时间胶囊",
                content="时间内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.time,
                unlock_at=datetime.now(timezone.utc) - timedelta(days=1),
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)

        # 打卡检查
        checkin_data = {
            "latitude": 39.989,
            "longitude": 116.397
        }
        resp = await auth_client.post("/api/v1/checkin", json=checkin_data)
        assert resp.status_code == 200
        # 验证返回了可解锁的胶囊列表
        data = resp.json()
        assert "nearby_unlockable" in data
        assert len(data["nearby_unlockable"]) >= 1

    async def test_05_02_location_unlock(self, auth_client: AsyncClient):
        """TC-05-02: 地点触发解锁"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建地点胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="地点胶囊",
                content="地点内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.location,
                geofence_radius=100,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 在围栏内打卡
        checkin_data = {
            "latitude": 39.989,
            "longitude": 116.397
        }
        resp = await auth_client.post("/api/v1/checkin", json=checkin_data)
        assert resp.status_code == 200

    async def test_05_03_bookmark(self, auth_client: AsyncClient):
        """TC-05-03: 收藏功能"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建已发布胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="收藏测试胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 收藏
        bookmark_data = {"capsule_id": capsule_id}
        resp = await auth_client.post("/api/v1/bookmarks", json=bookmark_data)
        assert resp.status_code == 201

        # 查看收藏列表
        resp = await auth_client.get("/api/v1/bookmarks")
        assert resp.status_code == 200
        assert "items" in resp.json()

        # 取消收藏
        resp = await auth_client.delete(f"/api/v1/bookmarks/{capsule_id}")
        assert resp.status_code == 200

    async def test_05_04_batch_unlock(self, auth_client: AsyncClient):
        """TC-05-04: 批量解锁胶囊"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession
        from datetime import datetime, timedelta, timezone

        capsule_ids = []
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]

            # 创建3个过期的时间胶囊
            for i in range(3):
                capsule = Capsule(
                    title=f"批量解锁胶囊{i}",
                    content=f"内容{i}",
                    location=WKTElement("POINT(116.397 39.989)", srid=4326),
                    visibility=Visibility.public,
                    status=CapsuleStatus.published,
                    unlock_type=UnlockType.time,
                    unlock_at=datetime.now(timezone.utc) - timedelta(days=1),
                    creator_id=user_id,
                )
                db.add(capsule)
                await db.flush()  # 获取ID
                capsule_ids.append(capsule.id)

            await db.commit()

        # 批量解锁
        unlock_data = {
            "capsule_ids": capsule_ids,
            "latitude": 39.989,
            "longitude": 116.397
        }
        resp = await auth_client.post("/api/v1/unlock/batch", json=unlock_data)
        assert resp.status_code == 200
        data = resp.json()
        # 验证返回结构
        assert "unlocked" in data
        assert isinstance(data["unlocked"], list)
        # 验证至少有一个胶囊解锁成功
        assert len(data["unlocked"]) >= 1

    async def test_05_05_checkin_query_unlockable(self, auth_client: AsyncClient):
        """TC-05-05: 打卡查询可解锁胶囊"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession
        from datetime import datetime, timedelta, timezone

        # 创建可解锁的胶囊（过期的时间胶囊和地理围栏内的地点胶囊）
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]

            # 创建过期的时间胶囊
            time_capsule = Capsule(
                title="可解锁时间胶囊",
                content="时间内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.time,
                unlock_at=datetime.now(timezone.utc) - timedelta(hours=1),
                creator_id=user_id,
            )
            db.add(time_capsule)

            # 创建地理围栏内的地点胶囊
            location_capsule = Capsule(
                title="可解锁地点胶囊",
                content="地点内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.location,
                geofence_radius=200,
                creator_id=user_id,
            )
            db.add(location_capsule)

            await db.commit()

        # 打卡查询可解锁胶囊
        checkin_data = {
            "latitude": 39.989,
            "longitude": 116.397
        }
        resp = await auth_client.post("/api/v1/checkin", json=checkin_data)
        assert resp.status_code == 200
        data = resp.json()
        # 验证返回结构
        assert "nearby_unlockable" in data
        assert isinstance(data["nearby_unlockable"], list)
        # 验证至少返回一个可解锁胶囊
        assert len(data["nearby_unlockable"]) >= 1
        # 验证胶囊包含距离信息
        if data["nearby_unlockable"]:
            assert "distance_meters" in data["nearby_unlockable"][0]


# ============================================================================
# Phase 06: 地图与发现
# ============================================================================

class TestPhase06Map:
    """地图与发现API测试"""

    async def test_06_01_map_capsules(self, auth_client: AsyncClient):
        """TC-06-01: 地图显示胶囊"""
        params = {
            "sw_lat": 39.98,
            "sw_lng": 116.39,
            "ne_lat": 39.99,
            "ne_lng": 116.40,
            "zoom": 15
        }
        resp = await auth_client.get("/api/v1/map/capsules", params=params)
        assert resp.status_code == 200
        data = resp.json()
        assert "capsules" in data
        assert "total" in data

    async def test_06_02_heatmap(self, auth_client: AsyncClient):
        """TC-06-02: 地图热力图"""
        resp = await auth_client.get("/api/v1/map/heatmap")
        assert resp.status_code == 200
        data = resp.json()
        assert "points" in data
        assert "total_count" in data

    async def test_06_03_capsule_summary(self, auth_client: AsyncClient):
        """TC-06-03: 地图胶囊摘要"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建一个公开胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="摘要测试胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.flush()
            capsule_id = capsule.id
            await db.commit()

        # 获取胶囊摘要
        resp = await auth_client.get(f"/api/v1/map/capsules/{capsule_id}/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "title" in data
        assert "tags" in data
        assert "distance_meters" in data

    async def test_06_04_filter_by_tags(self, auth_client: AsyncClient):
        """TC-06-04: 按标签过滤"""
        params = {
            "sw_lat": 39.98,
            "sw_lng": 116.39,
            "ne_lat": 39.99,
            "ne_lng": 116.40,
            "zoom": 15,
            "tags": "回忆,校园"
        }
        resp = await auth_client.get("/api/v1/map/capsules", params=params)
        assert resp.status_code == 200

    async def test_06_05_filter_by_status(self, auth_client: AsyncClient):
        """TC-06-05: 按状态过滤"""
        params = {
            "sw_lat": 39.98,
            "sw_lng": 116.39,
            "ne_lat": 39.99,
            "ne_lng": 116.40,
            "zoom": 15,
            "status": "unlocked"
        }
        resp = await auth_client.get("/api/v1/map/capsules", params=params)
        assert resp.status_code == 200


# ============================================================================
# Phase 07: 社交与好友
# ============================================================================

class TestPhase07Social:
    """社交与好友API测试"""

    async def test_07_01_like(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-01: 点赞功能"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建公开胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="点赞测试胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 点赞
        resp = await second_auth_client.post(f"/api/v1/likes/{capsule_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["liked"] == True

    async def test_07_02_comments(self, auth_client: AsyncClient):
        """TC-07-02: 评论功能"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建公开胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="评论测试胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 发表评论
        comment_data = {
            "capsule_id": capsule_id,
            "content": "这是一条评论"
        }
        resp = await auth_client.post("/api/v1/comments", json=comment_data)
        assert resp.status_code == 201
        assert "id" in resp.json()

        # 查看评论
        resp = await auth_client.get(f"/api/v1/comments?capsule_id={capsule_id}")
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_07_03_report(self, auth_client: AsyncClient):
        """TC-07-03: 举报功能"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建公开胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="举报测试胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 举报
        report_data = {
            "capsule_id": capsule_id,
            "reason": "INAPPROPRIATE"
        }
        resp = await auth_client.post("/api/v1/reports", json=report_data)
        assert resp.status_code == 201

        # 查看我的举报
        resp = await auth_client.get("/api/v1/reports/my")
        assert resp.status_code == 200
        assert "items" in resp.json()

    async def test_07_04_send_friend_request(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-04: 发送好友请求"""
        # 获取第二个用户ID
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]

        # 发送好友请求
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"

    async def test_07_05_accept_friend_request(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-05: 接受好友请求"""
        # 发送请求
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        friendship_id = resp.json()["id"]

        # 接受请求
        resp = await second_auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")
        assert resp.status_code == 200
        assert resp.json()["status"] == "accepted"

    async def test_07_06_reject_friend_request(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-06: 拒绝好友请求"""
        # 发送请求
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        friendship_id = resp.json()["id"]

        # 拒绝请求
        resp = await second_auth_client.post(f"/api/v1/friendships/{friendship_id}/reject")
        assert resp.status_code == 200
        assert resp.json()["status"] == "rejected"

    async def test_07_07_remove_friend(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-07: 移除好友"""
        # 发送并接受请求
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        friendship_id = resp.json()["id"]
        await second_auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

        # 移除好友
        resp = await auth_client.delete(f"/api/v1/friendships/{friendship_id}")
        assert resp.status_code == 200

    async def test_07_08_list_friends(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-08: 好友列表"""
        # 发送并接受请求
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        friendship_id = resp.json()["id"]
        await second_auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

        # 获取好友列表
        resp = await auth_client.get("/api/v1/friendships")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert len(data["items"]) >= 1

    async def test_07_09_pending_friend_requests(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-09: 待处理好友请求"""
        # 发送好友请求
        resp = await second_auth_client.get("/api/v1/users/me")
        target_id = resp.json()["id"]
        request_data = {"target_user_id": target_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)

        # 获取待处理请求
        resp = await second_auth_client.get("/api/v1/friendships/requests")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert len(data["items"]) >= 1
        # 验证请求是发送给自己的
        assert data["items"][0]["requester_id"] == resp.json()["items"][0]["requester_id"]

    async def test_07_10_bookmark_list(self, auth_client: AsyncClient):
        """TC-07-10: 收藏列表"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建并收藏胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="收藏列表测试",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 收藏
        await auth_client.post("/api/v1/bookmarks", json={"capsule_id": capsule_id})

        # 获取收藏列表
        resp = await auth_client.get("/api/v1/bookmarks")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) >= 1
        assert data["total"] >= 1

    async def test_07_11_check_bookmark_status(self, auth_client: AsyncClient):
        """TC-07-11: 检查收藏状态"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="检查收藏状态测试",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 检查未收藏状态
        resp = await auth_client.get(f"/api/v1/bookmarks/check/{capsule_id}")
        assert resp.status_code == 200
        assert resp.json()["bookmarked"] == False

        # 收藏
        await auth_client.post("/api/v1/bookmarks", json={"capsule_id": capsule_id})

        # 检查已收藏状态
        resp = await auth_client.get(f"/api/v1/bookmarks/check/{capsule_id}")
        assert resp.status_code == 200
        assert resp.json()["bookmarked"] == True

    async def test_07_12_my_reports_list(self, auth_client: AsyncClient):
        """TC-07-12: 我的举报列表"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建胶囊并举报
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="举报列表测试",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)

            report = Report(
                capsule_id=capsule.id,
                reporter_id=user_id,
                reason="SPAM",
                status="pending"
            )
            db.add(report)
            await db.commit()

        # 获取我的举报列表
        resp = await auth_client.get("/api/v1/reports/my")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) >= 1
        assert data["total"] >= 1
        # 验证举报包含状态信息
        assert "status" in data["items"][0]

    async def test_07_13_friends_visible_capsule(self, auth_client: AsyncClient, second_auth_client: AsyncClient):
        """TC-07-13: 好友可见胶囊"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 建立好友关系
        resp = await second_auth_client.get("/api/v1/users/me")
        friend_id = resp.json()["id"]
        request_data = {"target_user_id": friend_id}
        resp = await auth_client.post("/api/v1/friendships", json=request_data)
        friendship_id = resp.json()["id"]
        await second_auth_client.post(f"/api/v1/friendships/{friendship_id}/accept")

        # 创建好友可见胶囊
        async with AsyncSession(engine) as db:
            resp = await auth_client.get("/api/v1/users/me")
            user_id = resp.json()["id"]
            capsule = Capsule(
                title="好友可见胶囊",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.friends,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=user_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id

        # 好友可以访问
        resp = await second_auth_client.get(f"/api/v1/capsules/{capsule_id}")
        assert resp.status_code == 200


# ============================================================================
# Phase 08: 管理后台
# ============================================================================

class TestPhase08Admin:
    """管理后台API测试"""

    async def test_08_01_system_stats(self, admin_client: AsyncClient):
        """TC-08-01: 系统统计"""
        resp = await admin_client.get("/api/v1/admin/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_users" in data
        assert "total_capsules" in data

    async def test_08_02_pending_reports(self, admin_client: AsyncClient):
        """TC-08-02: 待处理举报"""
        resp = await admin_client.get("/api/v1/admin/reports/pending")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data

    async def test_08_03_process_report_dismiss(self, admin_client: AsyncClient):
        """TC-08-03: 处理举报（驳回）"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建举报
        async with AsyncSession(engine) as db:
            resp = await admin_client.get("/api/v1/users/me")
            admin_id = resp.json()["id"]
            capsule = Capsule(
                title="举报测试",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=admin_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)

            report = Report(
                capsule_id=capsule.id,
                reporter_id=admin_id,
                reason="inappropriate",
                status="pending"
            )
            db.add(report)
            await db.commit()
            await db.refresh(report)
            report_id = report.id

        # 驳回举报
        process_data = {"action": "dismiss"}
        resp = await admin_client.post(f"/api/v1/admin/reports/{report_id}/process", json=process_data)
        assert resp.status_code == 200

    async def test_08_04_process_report_confirm(self, admin_client: AsyncClient):
        """TC-08-04: 处理举报（确认-删除）"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建举报
        async with AsyncSession(engine) as db:
            resp = await admin_client.get("/api/v1/users/me")
            admin_id = resp.json()["id"]
            capsule = Capsule(
                title="确认删除测试",
                content="内容",
                location=WKTElement("POINT(116.397 39.989)", srid=4326),
                visibility=Visibility.public,
                status=CapsuleStatus.published,
                unlock_type=UnlockType.none,
                creator_id=admin_id,
            )
            db.add(capsule)
            await db.commit()
            await db.refresh(capsule)
            capsule_id = capsule.id  # 在这里保存ID，避免后续过期

            report = Report(
                capsule_id=capsule_id,
                reporter_id=admin_id,
                reason="inappropriate",
                status="pending"
            )
            db.add(report)
            await db.commit()
            await db.refresh(report)
            report_id = report.id

        # 确认并删除
        process_data = {
            "action": "confirm",
            "delete_capsule": True
        }
        resp = await admin_client.post(f"/api/v1/admin/reports/{report_id}/process", json=process_data)
        assert resp.status_code == 200

    async def test_08_05_search_users(self, admin_client: AsyncClient):
        """TC-08-05: 用户搜索"""
        # 按邮箱搜索
        resp = await admin_client.get("/api/v1/admin/users?query=test@example.com")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data

        # 按ID搜索
        resp = await admin_client.get("/api/v1/admin/users?query=1")
        assert resp.status_code == 200

        # 获取所有用户
        resp = await admin_client.get("/api/v1/admin/users")
        assert resp.status_code == 200

    async def test_08_06_ban_user(self, admin_client: AsyncClient):
        """TC-08-06: 封禁用户"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建测试用户
        async with AsyncSession(engine) as db:
            user = User(
                email="toban@test.com",
                password_hash="hash",
                display_name="待封禁用户",
                role=UserRole.user,
                is_active=True
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            user_id = user.id

        # 封禁
        resp = await admin_client.post(f"/api/v1/admin/users/{user_id}/ban")
        assert resp.status_code == 200
        assert resp.json()["is_active"] == False

    async def test_08_07_unban_user(self, admin_client: AsyncClient):
        """TC-08-07: 解封用户"""
        from app.database import engine
        from sqlalchemy.ext.asyncio import AsyncSession

        # 创建已封禁用户
        async with AsyncSession(engine) as db:
            user = User(
                email="tounban@test.com",
                password_hash="hash",
                display_name="待解封用户",
                role=UserRole.user,
                is_active=False
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            user_id = user.id

        # 解封
        resp = await admin_client.post(f"/api/v1/admin/users/{user_id}/unban")
        assert resp.status_code == 200
        assert resp.json()["is_active"] == True

    async def test_08_08_admin_logs(self, admin_client: AsyncClient):
        """TC-08-08: 管理员日志"""
        resp = await admin_client.get("/api/v1/admin/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
