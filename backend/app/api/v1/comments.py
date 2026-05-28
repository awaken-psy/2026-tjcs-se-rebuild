"""Comment API endpoints for capsule social interaction."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.rate_limit import limiter

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.capsule import Capsule, CapsuleStatus, Visibility
from app.models.comment import Comment
from app.models.user import User
from app.schemas.comment import (
    CommentCreate,
    CommentListResponse,
    CommentReplyResponse,
    CommentResponse,
    CommentWithRepliesResponse,
)

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post(
    "",
    response_model=CommentResponse,
    status_code=201,
    responses={
        400: {"description": "Invalid parent comment"},
        401: {"description": "Not authenticated"},
        404: {"description": "Capsule not found or not available"},
        422: {"description": "Validation error"},
    },
)
@limiter.limit("20/minute")
async def create_comment(
    request: Request,
    body: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    """Create a comment on a capsule.

    Per SOCL-02: Users can comment on public unlocked capsules.
    Per D-02: Comments support nested replies via parent_id.
    Per D-10: Comments cannot be deleted.
    Per D-27: Any user can comment on public unlocked capsule.
    """
    # Verify capsule exists and is available for commenting
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == body.capsule_id,
            Capsule.is_deleted == False,
            Capsule.status.in_([CapsuleStatus.published, CapsuleStatus.unlocked]),
        )
    )
    capsule = result.scalar_one_or_none()
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found or not available", "code": "CAPSULE_NOT_FOUND"},
        )

    # Visibility check: owner can always comment, others need public/friends
    if capsule.creator_id != current_user.id and capsule.visibility == Visibility.private:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found or not available", "code": "CAPSULE_NOT_FOUND"},
        )

    # If parent_id provided, verify it exists and belongs to same capsule
    if body.parent_id is not None:
        parent_result = await db.execute(
            select(Comment).where(
                Comment.id == body.parent_id,
                Comment.capsule_id == body.capsule_id,
            )
        )
        parent_comment = parent_result.scalar_one_or_none()
        if not parent_comment:
            raise HTTPException(
                status_code=400,
                detail={
                    "detail": "Parent comment not found on this capsule",
                    "code": "INVALID_PARENT",
                },
            )

    # Create comment
    comment = Comment(
        capsule_id=body.capsule_id,
        user_id=current_user.id,
        content=body.content,
        parent_id=body.parent_id,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)

    # Build response with user info
    return CommentResponse(
        id=comment.id,
        capsule_id=comment.capsule_id,
        user_id=comment.user_id,
        content=comment.content,
        parent_id=comment.parent_id,
        created_at=comment.created_at,
        user_display_name=current_user.display_name,
        user_avatar_url=current_user.avatar_url,
    )


@router.get(
    "",
    response_model=CommentListResponse,
    responses={
        401: {"description": "Not authenticated"},
        422: {"description": "Missing capsule_id parameter"},
    },
)
async def list_comments(
    capsule_id: int = Query(..., description="Capsule ID to get comments for"),
    sort_by: str = Query("latest", description="Sort by: latest or top"),
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CommentListResponse:
    """List comments for a capsule with nested replies.

    Per D-03: Comments sorted by time or heat/likes.
    Per D-21: Pagination with default page_size=20.
    """
    # Verify capsule is accessible
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == capsule_id,
            Capsule.is_deleted == False,
        )
    )
    capsule = result.scalar_one_or_none()
    if not capsule:
        # Return empty list for non-existent capsule
        return CommentListResponse(items=[], total=0, page=page, page_size=page_size)

    offset = (page - 1) * page_size

    # Count total root comments (parent_id is None)
    count_result = await db.execute(
        select(func.count(Comment.id)).where(
            Comment.capsule_id == capsule_id,
            Comment.parent_id.is_(None),
        )
    )
    total = count_result.scalar() or 0

    # Determine ordering
    if sort_by == "top":
        # For comments, we use created_at desc for both for now
        # Future: add comment_likes table for proper "top" sorting
        order_clause = Comment.created_at.desc()
    else:
        order_clause = Comment.created_at.desc()

    # Fetch root comments with user info and nested replies (with their users)
    root_result = await db.execute(
        select(Comment)
        .options(
            selectinload(Comment.user),
            selectinload(Comment.replies).selectinload(Comment.user),
        )
        .where(Comment.capsule_id == capsule_id, Comment.parent_id.is_(None))
        .order_by(order_clause)
        .offset(offset)
        .limit(page_size)
    )
    root_comments = root_result.scalars().all()

    # Build response with nested replies
    items = []
    for comment in root_comments:
        # Get replies, defaulting to empty list if None
        comment_replies = comment.replies or []
        # Sort by created_at ascending for replies (thread order)
        comment_replies = sorted(comment_replies, key=lambda r: r.created_at)

        replies = [
            CommentReplyResponse(
                id=reply.id,
                capsule_id=reply.capsule_id,
                user_id=reply.user_id,
                content=reply.content,
                parent_id=reply.parent_id,
                created_at=reply.created_at,
                user_display_name=reply.user.display_name if reply.user else None,
                user_avatar_url=reply.user.avatar_url if reply.user else None,
            )
            for reply in comment_replies
        ]
        items.append(
            CommentWithRepliesResponse(
                id=comment.id,
                capsule_id=comment.capsule_id,
                user_id=comment.user_id,
                content=comment.content,
                parent_id=comment.parent_id,
                created_at=comment.created_at,
                user_display_name=comment.user.display_name if comment.user else None,
                user_avatar_url=comment.user.avatar_url if comment.user else None,
                replies=replies,
            )
        )

    return CommentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )
