"""Heatmap precomputation service for campus capsule density."""
import threading
from datetime import datetime, timezone

from sqlalchemy import Numeric, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.capsule import Capsule, CapsuleStatus

# In-memory cache for precomputed heatmap data
_heatmap_cache: dict = {
    "points": [],  # [{lat, lng, intensity}]
    "updated_at": None,
    "total_count": 0,
}
_cache_lock = threading.Lock()


async def compute_heatmap() -> dict:
    """
    Precompute density grid for heatmap visualization.

    Per D-12: Runs every 5 minutes via APScheduler.
    Per D-22: Grid cells ~100m x 100m (0.001 degrees).
    """
    global _heatmap_cache

    async with AsyncSessionLocal() as db:
        stmt = (
            select(
                func.round(func.cast(func.ST_Y(Capsule.location), Numeric), 3).label("grid_lat"),
                func.round(func.cast(func.ST_X(Capsule.location), Numeric), 3).label("grid_lng"),
                func.count(Capsule.id).label("count"),
            )
            .where(
                Capsule.is_deleted == False,  # noqa: E712
                Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked]),
            )
            .group_by("grid_lat", "grid_lng")
        )

        result = await db.execute(stmt)
        rows = result.all()

        max_count = max(r.count for r in rows) if rows else 1

        points = [
            {
                "lat": float(r.grid_lat),
                "lng": float(r.grid_lng),
                "intensity": round(r.count / max_count, 4),
            }
            for r in rows
        ]

        new_cache = {
            "points": points,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "total_count": sum(r.count for r in rows),
        }

        with _cache_lock:
            _heatmap_cache = new_cache

        return {"processed": len(rows), "total_capsules": new_cache["total_count"]}


def get_heatmap_cache() -> dict:
    """Get cached heatmap data. Returns copy to prevent mutation."""
    with _cache_lock:
        return {
            "points": _heatmap_cache["points"].copy(),
            "updated_at": _heatmap_cache["updated_at"],
            "total_count": _heatmap_cache["total_count"],
        }


async def initialize_heatmap() -> None:
    """Initialize heatmap cache on app startup."""
    try:
        result = await compute_heatmap()
        print(f"Heatmap initialized: {result}")
    except Exception as e:
        print(f"Heatmap initialization failed: {e}")
