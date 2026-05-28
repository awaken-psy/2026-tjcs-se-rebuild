"""Map API endpoints for spatial capsule discovery."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.capsule import CapsuleStatus
from app.models.user import User
from app.schemas.map import (
    MapCapsuleSummary,
    MapCapsulesRequest,
    MapCapsulesResponse,
)
from app.schemas.user import ErrorResponse
from app.services.map import get_capsule_summary, get_capsules_in_bbox
from app.services.heatmap import get_heatmap_cache
from app.services.rate_limit import enforce_rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/map", tags=["map"])


class HeatmapResponse(BaseModel):
    """Response schema for heatmap data."""

    points: list[dict]
    updated_at: str | None
    total_count: int


@router.get(
    "/capsules",
    response_model=MapCapsulesResponse,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def get_map_capsules(
    sw_lat: float = Query(..., description="Southwest latitude"),
    sw_lng: float = Query(..., description="Southwest longitude"),
    ne_lat: float = Query(..., description="Northeast latitude"),
    ne_lng: float = Query(..., description="Northeast longitude"),
    zoom: int = Query(14, ge=1, le=20, description="Map zoom level"),
    tags: str | None = Query(None, description="Comma-separated tags"),
    status: CapsuleStatus | None = Query(None, description="Filter by status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MapCapsulesResponse:
    """Query capsules within bounding box for map display."""
    enforce_rate_limit(current_user.id, limit=30, window=60)

    try:
        map_request = MapCapsulesRequest(
            sw_lat=sw_lat,
            sw_lng=sw_lng,
            ne_lat=ne_lat,
            ne_lng=ne_lng,
            zoom=zoom,
            tags=tags,
            status=status,
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e.errors()[0]["msg"]))

    capsules = await get_capsules_in_bbox(db, map_request, current_user.id)
    return MapCapsulesResponse(capsules=capsules, total=len(capsules))


@router.get(
    "/capsules/{capsule_id}/summary",
    response_model=MapCapsuleSummary,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
)
async def get_capsule_summary_endpoint(
    capsule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MapCapsuleSummary:
    """Get capsule summary for pin tap."""
    summary = await get_capsule_summary(db, capsule_id, current_user.id)
    if summary is None:
        raise HTTPException(
            status_code=404,
            detail=ErrorResponse(
                detail="Capsule not found or not accessible",
                code="CAPSULE_NOT_FOUND",
            ).model_dump(),
        )
    return MapCapsuleSummary(**summary)


@router.get(
    "/tags",
    responses={401: {"model": ErrorResponse}},
)
async def get_popular_tags(
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get most frequently used tags across all capsules."""
    from sqlalchemy import text

    result = await db.execute(text("""
        SELECT tag, count(*) as cnt
        FROM (
            SELECT jsonb_array_elements_text(tags::jsonb) AS tag
            FROM capsules
            WHERE is_deleted = false
              AND tags IS NOT NULL
              AND tags != '[]'
              AND tags != ''
        ) sub
        GROUP BY tag
        ORDER BY cnt DESC
        LIMIT :limit
    """), {"limit": limit})
    tags = [row[0] for row in result.fetchall()]
    return {"tags": tags}


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    responses={401: {"model": ErrorResponse}},
)
async def get_heatmap(
    current_user: User = Depends(get_current_user),
) -> HeatmapResponse:
    """Get precomputed heatmap data for campus capsule density."""
    cache = get_heatmap_cache()
    return HeatmapResponse(
        points=cache["points"],
        updated_at=cache["updated_at"],
        total_count=cache["total_count"],
    )
