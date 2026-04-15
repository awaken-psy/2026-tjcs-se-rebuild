from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.avatars import router as avatars_router
from app.api.v1.bookmarks import router as bookmarks_router
from app.api.v1.capsules import router as capsules_router
from app.api.v1.checkin import router as checkin_router
from app.api.v1.comments import router as comments_router
from app.api.v1.friendships import router as friendships_router
from app.api.v1.health import router as health_router
from app.api.v1.likes import router as likes_router
from app.api.v1.map import router as map_router
from app.api.v1.media import router as media_router
from app.api.v1.reports import router as reports_router
from app.api.v1.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(capsules_router)
api_router.include_router(media_router)
api_router.include_router(avatars_router)
api_router.include_router(bookmarks_router, tags=["bookmarks"])
api_router.include_router(likes_router, tags=["likes"])
api_router.include_router(checkin_router, tags=["checkin"])
api_router.include_router(comments_router, tags=["comments"])
api_router.include_router(map_router, tags=["map"])
api_router.include_router(reports_router, tags=["reports"])
api_router.include_router(admin_router, tags=["admin"])
api_router.include_router(friendships_router, tags=["friendships"])
