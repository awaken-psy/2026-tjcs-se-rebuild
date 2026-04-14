"""Map service for spatial capsule queries."""
import json
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.capsule import Capsule, CapsuleStatus, Visibility
from app.schemas.map import MapCapsuleItem, MapCapsulesRequest

logger = logging.getLogger(__name__)


async def get_capsules_in_bbox(
    db: AsyncSession,
    request: MapCapsulesRequest,
    user_id: int | None = None,
) -> list[MapCapsuleItem]:
    """Query capsules within bounding box using PostGIS ST_Within."""
    bbox = func.ST_MakeEnvelope(
        request.sw_lng,
        request.sw_lat,
        request.ne_lng,
        request.ne_lat,
        4326,
    )

    stmt = (
        select(
            Capsule,
            func.ST_Y(Capsule.location).label("latitude"),
            func.ST_X(Capsule.location).label("longitude"),
        )
        .where(Capsule.is_deleted == False)  # noqa: E712
        .where(Capsule.visibility == Visibility.public)
        .where(func.ST_Within(Capsule.location, bbox))
    )

    if request.status:
        stmt = stmt.where(Capsule.status == request.status)
    else:
        stmt = stmt.where(
            Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked])
        )

    tags_list = request.get_tags_list()
    if tags_list:
        for tag in tags_list:
            stmt = stmt.where(Capsule.tags.contains(json.dumps([tag])))

    result = await db.execute(stmt)
    rows = result.all()

    items: list[MapCapsuleItem] = []
    for capsule, latitude, longitude in rows:
        tags = None
        if capsule.tags:
            try:
                tags = (
                    json.loads(capsule.tags)
                    if isinstance(capsule.tags, str)
                    else capsule.tags
                )
            except (json.JSONDecodeError, TypeError):
                tags = None

        items.append(
            MapCapsuleItem(
                id=capsule.id,
                title=capsule.title,
                latitude=latitude or 0.0,
                longitude=longitude or 0.0,
                tags=tags,
                status=capsule.status,
                unlock_type=capsule.unlock_type,
            )
        )
    return items


async def get_capsule_summary(
    db: AsyncSession,
    capsule_id: int,
    user_id: int,
) -> dict | None:
    """Get capsule summary for map pin tap with visibility check."""
    stmt = (
        select(Capsule)
        .where(Capsule.id == capsule_id)
        .where(Capsule.is_deleted == False)  # noqa: E712
    )
    result = await db.execute(stmt)
    capsule = result.scalar_one_or_none()

    if capsule is None:
        return None

    if capsule.visibility == Visibility.private and capsule.creator_id != user_id:
        return None

    tags = None
    if capsule.tags:
        try:
            tags = (
                json.loads(capsule.tags)
                if isinstance(capsule.tags, str)
                else capsule.tags
            )
        except (json.JSONDecodeError, TypeError):
            tags = None

    lat_stmt = select(func.ST_Y(Capsule.location)).where(Capsule.id == capsule_id)
    lng_stmt = select(func.ST_X(Capsule.location)).where(Capsule.id == capsule_id)
    lat_result = await db.execute(lat_stmt)
    lng_result = await db.execute(lng_stmt)

    return {
        "id": capsule.id,
        "title": capsule.title,
        "tags": tags,
        "status": capsule.status,
        "unlock_type": capsule.unlock_type,
        "visibility": capsule.visibility.value,
        "created_at": capsule.created_at,
        "latitude": lat_result.scalar() or 0.0,
        "longitude": lng_result.scalar() or 0.0,
    }
