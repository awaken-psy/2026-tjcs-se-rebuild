"""Map service for spatial capsule queries."""
import json
import logging

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.capsule import Capsule, CapsuleStatus, Visibility
from app.models.friendship import Friendship, FriendshipStatus
from app.models.like import Like
from app.models.bookmark import Bookmark
from app.models.comment import Comment
from app.schemas.map import MapCapsuleItem, MapCapsulesRequest

logger = logging.getLogger(__name__)


async def get_capsules_in_bbox(
    db: AsyncSession,
    request: MapCapsulesRequest,
    user_id: int | None = None,
) -> list[MapCapsuleItem]:
    """Query capsules within bounding box using PostGIS ST_Within.

    Visibility rules per FRND-01, FRND-02:
    - Public capsules: visible to everyone
    - Friends capsules: visible to creator and their accepted friends
    - Private capsules: visible only to creator (handled elsewhere)
    """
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
        .where(func.ST_Within(Capsule.location, bbox))
    )

    # Build visibility conditions
    # Base: public capsules are always visible
    visibility_conditions = [Capsule.visibility == Visibility.public]

    if user_id is not None:
        # Owner can always see their own capsules
        visibility_conditions.append(Capsule.creator_id == user_id)

        # Friends can see friends-only capsules from their friends
        # Get friend IDs (both directions, accepted status only)
        friend_ids_subquery = (
            select(Friendship.accepter_id).where(
                Friendship.requester_id == user_id,
                Friendship.status == FriendshipStatus.accepted
            ).union(
                select(Friendship.requester_id).where(
                    Friendship.accepter_id == user_id,
                    Friendship.status == FriendshipStatus.accepted
                )
            )
        )

        # Add friends-only condition
        visibility_conditions.append(
            and_(
                Capsule.visibility == Visibility.friends,
                Capsule.creator_id.in_(friend_ids_subquery)
            )
        )

    stmt = stmt.where(or_(*visibility_conditions))

    if request.status:
        stmt = stmt.where(Capsule.status == request.status)
    else:
        stmt = stmt.where(
            Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked])
        )

    tags_list = request.get_tags_list()
    if tags_list:
        for tag in tags_list:
            stmt = stmt.where(Capsule.tags.contains(json.dumps([tag], ensure_ascii=False)))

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
                visibility=capsule.visibility.value,
            )
        )
    return items


async def get_capsule_summary(
    db: AsyncSession,
    capsule_id: int,
    user_id: int,
) -> dict | None:
    """Get capsule summary for map pin tap with visibility check.

    Visibility rules per FRND-01, FRND-02, D-24:
    - Owner can always access
    - Public capsules: accessible to everyone
    - Friends capsules: accessible to creator's accepted friends
    - Private capsules: accessible to bookmarked users (D-24)
    """
    stmt = (
        select(Capsule)
        .where(Capsule.id == capsule_id)
        .where(Capsule.is_deleted == False)  # noqa: E712
    )
    result = await db.execute(stmt)
    capsule = result.scalar_one_or_none()

    if capsule is None:
        return None

    # Owner can always access
    if capsule.creator_id == user_id:
        pass  # Allow access
    elif capsule.visibility == Visibility.public:
        pass  # Public capsules are accessible
    elif capsule.visibility == Visibility.friends:
        # Check if user is a friend of creator
        is_friend = await _is_friend_of(db, user_id, capsule.creator_id)
        if not is_friend:
            return None
    elif capsule.visibility == Visibility.private:
        # Per D-24: Check if user has bookmarked the capsule
        is_bookmarked = await _has_bookmarked(db, user_id, capsule_id)
        if not is_bookmarked:
            return None
    else:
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

    # Fetch interaction data
    likes_count = await _get_likes_count(db, capsule_id)
    comments_count = await _get_comments_count(db, capsule_id)
    is_liked = await _has_liked(db, user_id, capsule_id)
    is_bookmarked = await _has_bookmarked(db, user_id, capsule_id)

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
        "geofence_radius": capsule.geofence_radius or 100,
        "unlock_at": capsule.unlock_at,
        "distance_meters": None,
        "likes_count": likes_count,
        "comments_count": comments_count,
        "is_liked": is_liked,
        "is_bookmarked": is_bookmarked,
    }


async def _is_friend_of(db: AsyncSession, user_id: int, creator_id: int) -> bool:
    """Check if user_id is a confirmed friend of creator_id."""
    if user_id == creator_id:
        return True
    result = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == user_id,
                    Friendship.accepter_id == creator_id
                ),
                and_(
                    Friendship.requester_id == creator_id,
                    Friendship.accepter_id == user_id
                )
            ),
            Friendship.status == FriendshipStatus.accepted
        )
    )
    return result.scalar_one_or_none() is not None


async def _has_bookmarked(db: AsyncSession, user_id: int, capsule_id: int) -> bool:
    """Check if user has bookmarked the capsule. Per D-24."""
    result = await db.execute(
        select(Bookmark).where(
            Bookmark.user_id == user_id,
            Bookmark.capsule_id == capsule_id
        )
    )
    return result.scalar_one_or_none() is not None


async def _get_likes_count(db: AsyncSession, capsule_id: int) -> int:
    """Get total likes count for a capsule."""
    result = await db.execute(
        select(func.count(Like.id)).where(Like.capsule_id == capsule_id)
    )
    return result.scalar() or 0


async def _get_comments_count(db: AsyncSession, capsule_id: int) -> int:
    """Get total comments count for a capsule."""
    result = await db.execute(
        select(func.count(Comment.id)).where(Comment.capsule_id == capsule_id)
    )
    return result.scalar() or 0


async def _has_liked(db: AsyncSession, user_id: int, capsule_id: int) -> bool:
    """Check if user has liked the capsule."""
    result = await db.execute(
        select(Like).where(
            Like.user_id == user_id,
            Like.capsule_id == capsule_id
        )
    )
    return result.scalar_one_or_none() is not None
