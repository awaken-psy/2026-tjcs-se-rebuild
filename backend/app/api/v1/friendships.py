"""Friendship API endpoints for friend request lifecycle."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.friendship import Friendship, FriendshipStatus
from app.models.user import User
from app.schemas.friendship import (
    FriendListResponse,
    FriendRequestCreate,
    FriendshipResponse,
    UserInfo,
)

router = APIRouter(prefix="/friendships", tags=["friendships"])

# D-16: 7-day expiration for friend requests
REQUEST_EXPIRY_DAYS = 7


def _is_expired(friendship: Friendship) -> bool:
    """Check if a pending friend request has expired (D-16: 7 days)."""
    if friendship.status != FriendshipStatus.pending:
        return False
    expiry_time = friendship.created_at + timedelta(days=REQUEST_EXPIRY_DAYS)
    return datetime.now(timezone.utc) > expiry_time


async def get_friend_ids(db: AsyncSession, user_id: int) -> list[int]:
    """
    Get list of friend user IDs for visibility filtering.

    Returns IDs of users who have accepted friendships with the given user.
    Filters out expired requests (D-16).
    """
    expiry_threshold = datetime.now(timezone.utc) - timedelta(days=REQUEST_EXPIRY_DAYS)

    # Query both directions where status=accepted and not expired
    result = await db.execute(
        select(Friendship)
        .where(
            or_(Friendship.requester_id == user_id, Friendship.accepter_id == user_id),
            Friendship.status == FriendshipStatus.accepted,
            Friendship.created_at > expiry_threshold,
        )
    )
    friendships = result.scalars().all()

    friend_ids = []
    for f in friendships:
        if f.requester_id == user_id:
            friend_ids.append(f.accepter_id)
        else:
            friend_ids.append(f.requester_id)

    return friend_ids


@router.post(
    "",
    response_model=FriendshipResponse,
    status_code=201,
    responses={
        400: {"description": "Cannot friend yourself"},
        401: {"description": "Not authenticated"},
        404: {"description": "Target user not found"},
        409: {"description": "Already friends or request pending"},
    },
)
async def send_friend_request(
    body: FriendRequestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FriendshipResponse:
    """Send a friend request. Per D-13: user can send request to another user."""
    # D-13: Block self-friending
    if body.target_user_id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail={"detail": "Cannot friend yourself", "code": "SELF_FRIEND"},
        )

    # Verify target user exists
    target_user = await db.execute(
        select(User).where(User.id == body.target_user_id)
    )
    if not target_user.scalar_one_or_none():
        raise HTTPException(
            status_code=404,
            detail={"detail": "Target user not found", "code": "USER_NOT_FOUND"},
        )

    # Check for existing friendship in either direction
    existing = await db.execute(
        select(Friendship).where(
            or_(
                and_(
                    Friendship.requester_id == current_user.id,
                    Friendship.accepter_id == body.target_user_id,
                ),
                and_(
                    Friendship.requester_id == body.target_user_id,
                    Friendship.accepter_id == current_user.id,
                ),
            )
        )
    )
    friendship = existing.scalar_one_or_none()

    if friendship:
        # Check if expired (D-16)
        if _is_expired(friendship):
            # Expired requests can be resent - update to pending
            friendship.status = FriendshipStatus.pending
            friendship.created_at = datetime.now(timezone.utc)
            await db.commit()
            await db.refresh(friendship)
        elif friendship.status == FriendshipStatus.accepted:
            raise HTTPException(
                status_code=409,
                detail={"detail": "Already friends", "code": "ALREADY_FRIENDS"},
            )
        elif friendship.status == FriendshipStatus.pending:
            raise HTTPException(
                status_code=409,
                detail={"detail": "Request already pending", "code": "REQUEST_PENDING"},
            )
        elif friendship.status == FriendshipStatus.rejected:
            # D-17: No cooldown after rejection - can resend
            friendship.status = FriendshipStatus.pending
            friendship.created_at = datetime.now(timezone.utc)
            await db.commit()
            await db.refresh(friendship)
    else:
        # Create new friendship request
        friendship = Friendship(
            requester_id=current_user.id,
            accepter_id=body.target_user_id,
            status=FriendshipStatus.pending,
        )
        db.add(friendship)
        await db.commit()
        await db.refresh(friendship)

    # Get the other user's info for the response
    other_user = await db.execute(
        select(User).where(User.id == body.target_user_id)
    )
    other = other_user.scalar_one()

    return FriendshipResponse(
        id=friendship.id,
        requester_id=friendship.requester_id,
        accepter_id=friendship.accepter_id,
        status=friendship.status.value,
        created_at=friendship.created_at,
        user_info=UserInfo(
            id=other.id,
            display_name=other.display_name,
            avatar_url=other.avatar_url,
        ),
    )


@router.post(
    "/{friendship_id}/accept",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Only accepter can accept"},
        404: {"description": "Friend request not found"},
    },
)
async def accept_friend_request(
    friendship_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Accept a friend request. Per D-12: only accepter can accept."""
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()

    if not friendship:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Friend request not found", "code": "REQUEST_NOT_FOUND"},
        )

    # D-12: Only accepter can accept
    if friendship.accepter_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail={"detail": "Only the recipient can accept this request", "code": "NOT_AUTHORIZED"},
        )

    # Check if expired (D-16)
    if _is_expired(friendship):
        raise HTTPException(
            status_code=404,
            detail={"detail": "Friend request has expired", "code": "REQUEST_EXPIRED"},
        )

    if friendship.status != FriendshipStatus.pending:
        raise HTTPException(
            status_code=400,
            detail={"detail": "Request is not pending", "code": "INVALID_STATUS"},
        )

    friendship.status = FriendshipStatus.accepted
    await db.commit()

    return {"status": "accepted"}


@router.post(
    "/{friendship_id}/reject",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Only accepter can reject"},
        404: {"description": "Friend request not found"},
    },
)
async def reject_friend_request(
    friendship_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Reject a friend request. Per D-12: only accepter can reject."""
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()

    if not friendship:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Friend request not found", "code": "REQUEST_NOT_FOUND"},
        )

    # D-12: Only accepter can reject
    if friendship.accepter_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail={"detail": "Only the recipient can reject this request", "code": "NOT_AUTHORIZED"},
        )

    # Check if expired (D-16)
    if _is_expired(friendship):
        raise HTTPException(
            status_code=404,
            detail={"detail": "Friend request has expired", "code": "REQUEST_EXPIRED"},
        )

    if friendship.status != FriendshipStatus.pending:
        raise HTTPException(
            status_code=400,
            detail={"detail": "Request is not pending", "code": "INVALID_STATUS"},
        )

    friendship.status = FriendshipStatus.rejected
    await db.commit()

    return {"status": "rejected"}


@router.get(
    "",
    response_model=FriendListResponse,
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def list_friends(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (D-21)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FriendListResponse:
    """
    List accepted friends.

    Per D-21: Pagination with 20 per page default.
    Per D-16: Filter expired requests.
    """
    offset = (page - 1) * page_size
    expiry_threshold = datetime.now(timezone.utc) - timedelta(days=REQUEST_EXPIRY_DAYS)

    # Count total accepted friendships (not expired)
    count_result = await db.execute(
        select(func.count(Friendship.id)).where(
            or_(
                Friendship.requester_id == current_user.id,
                Friendship.accepter_id == current_user.id,
            ),
            Friendship.status == FriendshipStatus.accepted,
            Friendship.created_at > expiry_threshold,
        )
    )
    total = count_result.scalar() or 0

    # Fetch accepted friendships (not expired)
    result = await db.execute(
        select(Friendship)
        .where(
            or_(
                Friendship.requester_id == current_user.id,
                Friendship.accepter_id == current_user.id,
            ),
            Friendship.status == FriendshipStatus.accepted,
            Friendship.created_at > expiry_threshold,
        )
        .order_by(Friendship.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    friendships = result.scalars().all()

    # Build response with user info
    items = []
    for f in friendships:
        other_user_id = f.accepter_id if f.requester_id == current_user.id else f.requester_id
        other_user = await db.execute(select(User).where(User.id == other_user_id))
        other = other_user.scalar_one()

        items.append(
            FriendshipResponse(
                id=f.id,
                requester_id=f.requester_id,
                accepter_id=f.accepter_id,
                status=f.status.value,
                created_at=f.created_at,
                user_info=UserInfo(
                    id=other.id,
                    display_name=other.display_name,
                    avatar_url=other.avatar_url,
                ),
            )
        )

    return FriendListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/requests",
    response_model=FriendListResponse,
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def list_pending_requests(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (D-21)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FriendListResponse:
    """
    List pending friend requests received by the current user.

    Per D-16: Filter expired requests.
    """
    offset = (page - 1) * page_size
    expiry_threshold = datetime.now(timezone.utc) - timedelta(days=REQUEST_EXPIRY_DAYS)

    # Count total pending requests (not expired)
    count_result = await db.execute(
        select(func.count(Friendship.id)).where(
            Friendship.accepter_id == current_user.id,
            Friendship.status == FriendshipStatus.pending,
            Friendship.created_at > expiry_threshold,
        )
    )
    total = count_result.scalar() or 0

    # Fetch pending requests (not expired)
    result = await db.execute(
        select(Friendship)
        .where(
            Friendship.accepter_id == current_user.id,
            Friendship.status == FriendshipStatus.pending,
            Friendship.created_at > expiry_threshold,
        )
        .order_by(Friendship.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    friendships = result.scalars().all()

    # Build response with user info
    items = []
    for f in friendships:
        other_user = await db.execute(select(User).where(User.id == f.requester_id))
        other = other_user.scalar_one()

        items.append(
            FriendshipResponse(
                id=f.id,
                requester_id=f.requester_id,
                accepter_id=f.accepter_id,
                status=f.status.value,
                created_at=f.created_at,
                user_info=UserInfo(
                    id=other.id,
                    display_name=other.display_name,
                    avatar_url=other.avatar_url,
                ),
            )
        )

    return FriendListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete(
    "/{friendship_id}",
    status_code=200,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized to delete"},
        404: {"description": "Friendship not found"},
    },
)
async def remove_friend(
    friendship_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Remove a friend.

    Per D-18: Silent deletion - no notification.
    Either party can delete an accepted friendship.
    """
    result = await db.execute(
        select(Friendship).where(Friendship.id == friendship_id)
    )
    friendship = result.scalar_one_or_none()

    if not friendship:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Friendship not found", "code": "FRIENDSHIP_NOT_FOUND"},
        )

    # Verify user is part of this friendship
    if friendship.requester_id != current_user.id and friendship.accepter_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail={"detail": "Not authorized to delete this friendship", "code": "NOT_AUTHORIZED"},
        )

    # Only allow deletion of accepted friendships (for friend removal)
    # Or deletion of own pending requests
    if friendship.status == FriendshipStatus.accepted:
        # D-18: Silent deletion - hard delete
        await db.delete(friendship)
        await db.commit()
        return {"detail": "Friend removed"}
    elif friendship.status == FriendshipStatus.pending:
        # Allow cancelling own sent requests
        if friendship.requester_id == current_user.id:
            await db.delete(friendship)
            await db.commit()
            return {"detail": "Friend request cancelled"}
        else:
            # Allow declining received requests
            await db.delete(friendship)
            await db.commit()
            return {"detail": "Friend request declined"}

    raise HTTPException(
        status_code=400,
        detail={"detail": "Cannot delete this friendship", "code": "INVALID_STATUS"},
    )
