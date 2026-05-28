from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from app.api.v1.router import api_router
from app.config import settings
from app.rate_limit import limiter


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    # --- Startup ---
    # Set up APScheduler for daily cleanup
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger

    scheduler = AsyncIOScheduler()

    from app.database import AsyncSessionLocal
    from app.services.cleanup import cleanup_old_drafts

    async def daily_cleanup():
        """Run cleanup task daily at 3 AM (per D-27)."""
        async with AsyncSessionLocal() as db:
            try:
                stats = await cleanup_old_drafts(db, days=30)
                print(f"Cleanup completed: {stats}")
            except Exception as e:
                print(f"Cleanup failed: {e}")

    scheduler.add_job(
        daily_cleanup,
        CronTrigger(hour=3, minute=0),
        id="cleanup_old_drafts",
        name="Cleanup old draft capsules and media",
        replace_existing=True,
    )

    # Time-triggered unlock check (per D-04: every minute)
    from app.services.unlock import time_unlock_check

    async def scheduled_time_unlock():
        """Run time unlock check every minute."""
        async with AsyncSessionLocal() as db:
            try:
                stats = await time_unlock_check(db)
                if stats["unlocked_count"] > 0:
                    print(f"Time unlock completed: {stats}")
            except Exception as e:
                print(f"Time unlock check failed: {e}")

    scheduler.add_job(
        scheduled_time_unlock,
        CronTrigger(minute="*"),  # Every minute
        id="time_unlock_check",
        name="Check and unlock time-triggered capsules",
        replace_existing=True,
    )

    # Heatmap precomputation (per D-12: every 5 minutes)
    from app.services.heatmap import compute_heatmap, initialize_heatmap

    # Initialize heatmap cache on startup
    await initialize_heatmap()

    scheduler.add_job(
        compute_heatmap,
        CronTrigger(minute="*/5"),  # Every 5 minutes
        id="heatmap_compute",
        name="Precompute heatmap density grid",
        replace_existing=True,
    )

    scheduler.start()

    # Ensure MinIO bucket exists (per RESEARCH.md pitfall 4)
    try:
        from app.services.minio import get_minio_service

        minio_service = get_minio_service()
        minio_service.ensure_bucket_exists()
        print(f"MinIO bucket '{settings.MINIO_BUCKET}' ready")
    except Exception as e:
        print(f"MinIO bucket init failed (non-fatal): {e}")

    yield  # Application is running

    # --- Shutdown ---
    scheduler.shutdown()


app = FastAPI(
    title=settings.APP_NAME,
    description="时光胶囊·校园 - v1.5 后端API\n\n功能验证测试版本，包含所有核心功能模块",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8081",
        "http://localhost:19000",
        "http://localhost:19006",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")
