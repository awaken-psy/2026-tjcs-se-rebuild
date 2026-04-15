"""Admin API endpoints for administrative functions."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth import get_current_user, require_role
from app.database import get_db
from app.models.admin_log import AdminActionType, AdminLog
from app.models.capsule import Capsule
from app.models.report import Report, ReportStatus
from app.models.user import User, UserRole
from app.schemas.admin import (
    AdminLogListResponse,
    AdminLogResponse,
    ProcessReportAction,
    ProcessReportRequest,
    ProcessReportResponse,
    SystemStatsResponse,
    UserManageResponse,
    UserSearchRequest,
)
from app.schemas.report import ReportListResponse, ReportResponse
from app.services.push import get_push_service
from app.services.stats import get_system_stats

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/stats",
    response_model=SystemStatsResponse,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
    },
)
async def get_admin_stats(
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> SystemStatsResponse:
    """
    Get system statistics dashboard per D-21, D-22, D-23.

    Returns 4 metrics:
    - total_users: Total number of users in the system
    - total_capsules: Total number of non-deleted capsules
    - daily_active_users: Users with updated_at today
    - daily_unlock_events: Capsules unlocked today
    """
    stats = await get_system_stats(db)
    return SystemStatsResponse(**stats)


@router.get(
    "/logs",
    response_model=AdminLogListResponse,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
    },
)
async def list_admin_logs(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> AdminLogListResponse:
    """
    List admin action logs per D-20.

    Returns paginated list of admin actions with:
    - admin name
    - action type
    - target type and ID
    - timestamp
    """
    offset = (page - 1) * page_size

    # Count total
    count_result = await db.execute(select(func.count(AdminLog.id)))
    total = count_result.scalar() or 0

    # Fetch page with admin info
    result = await db.execute(
        select(AdminLog)
        .options(selectinload(AdminLog.admin))
        .order_by(AdminLog.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    logs = result.scalars().all()

    items = [
        AdminLogResponse(
            id=log.id,
            admin_id=log.admin_id,
            admin_name=log.admin.display_name if log.admin else None,
            action_type=log.action_type.value,
            target_type=log.target_type,
            target_id=log.target_id,
            created_at=log.created_at,
        )
        for log in logs
    ]

    return AdminLogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/reports/pending",
    response_model=ReportListResponse,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
    },
)
async def list_pending_reports(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """List pending reports for admin processing."""
    offset = (page - 1) * page_size

    # Count total pending reports
    count_result = await db.execute(
        select(func.count(Report.id)).where(Report.status == ReportStatus.pending)
    )
    total = count_result.scalar() or 0

    # Fetch page with capsule and reporter info
    result = await db.execute(
        select(Report)
        .options(
            selectinload(Report.capsule),
            selectinload(Report.reporter),
        )
        .where(Report.status == ReportStatus.pending)
        .order_by(Report.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    reports = result.scalars().all()

    items = []
    for report in reports:
        # Extract reason value (strip details if appended)
        reason_value = report.reason.split(":")[0] if ":" in report.reason else report.reason
        details = report.reason.split(": ", 1)[1] if ": " in report.reason else None

        items.append(
            ReportResponse(
                id=report.id,
                capsule_id=report.capsule_id,
                capsule_title=report.capsule.title if report.capsule else None,
                reporter_id=report.reporter_id or 0,
                reason=reason_value,
                details=details,
                status=report.status.value,
                created_at=report.created_at,
            )
        )

    return ReportListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/reports/{report_id}/process",
    response_model=ProcessReportResponse,
    responses={
        400: {"description": "Report already processed or invalid action"},
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
        404: {"description": "Report not found"},
    },
)
async def process_report(
    report_id: int,
    body: ProcessReportRequest,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> ProcessReportResponse:
    """Process a report (dismiss or confirm with actions)."""
    # Get report with capsule and reporter
    result = await db.execute(
        select(Report)
        .options(
            selectinload(Report.capsule),
            selectinload(Report.reporter),
        )
        .where(Report.id == report_id)
    )
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Report not found", "code": "REPORT_NOT_FOUND"},
        )

    # Check if report is still pending
    if report.status != ReportStatus.pending:
        raise HTTPException(
            status_code=400,
            detail={
                "detail": "Report has already been processed",
                "code": "REPORT_ALREADY_PROCESSED",
            },
        )

    # Get capsule for actions
    capsule = report.capsule
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found", "code": "CAPSULE_NOT_FOUND"},
        )

    # Process based on action
    if body.action == ProcessReportAction.dismiss:
        # Dismiss: mark as reviewed
        report.status = ReportStatus.reviewed

        # Create admin log
        admin_log = AdminLog(
            admin_id=current_user.id,
            action_type=AdminActionType.report_dismiss,
            target_type="report",
            target_id=report.id,
        )
        db.add(admin_log)

        action_taken = "dismissed"

    elif body.action == ProcessReportAction.confirm:
        # Confirm: mark as resolved
        report.status = ReportStatus.resolved

        # Determine action type based on what was done
        action_type = None

        # Delete capsule if requested
        if body.delete_capsule:
            capsule.is_deleted = True
            action_type = AdminActionType.report_confirm_capsule_delete

        # Ban creator if requested
        if body.ban_creator and capsule.creator_id:
            creator_result = await db.execute(
                select(User).where(User.id == capsule.creator_id)
            )
            creator = creator_result.scalar_one_or_none()
            if creator:
                creator.is_active = False
                if action_type is None:
                    action_type = AdminActionType.report_confirm_user_ban
                else:
                    # Both delete and ban, prioritize delete action
                    action_type = AdminActionType.report_confirm_capsule_delete

        # Warn creator if requested
        if body.warn_creator and capsule.creator_id:
            push_service = get_push_service()
            await push_service.send_notification(
                db,
                [capsule.creator_id],
                title="Capsule Warning",
                content="Your capsule was reported and a warning has been issued. Please review our content guidelines.",
            )
            if action_type is None:
                action_type = AdminActionType.report_confirm_user_warn

        # Create admin log
        if action_type:
            admin_log = AdminLog(
                admin_id=current_user.id,
                action_type=action_type,
                target_type="report",
                target_id=report.id,
            )
            db.add(admin_log)
        else:
            # Confirm with no actions - still log it
            admin_log = AdminLog(
                admin_id=current_user.id,
                action_type=AdminActionType.report_dismiss,  # Use dismiss as default
                target_type="report",
                target_id=report.id,
            )
            db.add(admin_log)

        action_taken = "confirmed"

    else:
        raise HTTPException(
            status_code=400,
            detail={"detail": "Invalid action", "code": "INVALID_ACTION"},
        )

    # Notify reporter about the result
    if report.reporter_id:
        push_service = get_push_service()
        notification_title = "Report Processed"
        notification_content = f"Your report has been {action_taken}."

        if body.action == ProcessReportAction.dismiss:
            notification_content = "Your report has been reviewed. No action was taken."
        elif body.action == ProcessReportAction.confirm:
            notification_content = "Your report has been confirmed. Thank you for helping keep our community safe."

        await push_service.send_notification(
            db,
            [report.reporter_id],
            title=notification_title,
            content=notification_content,
        )

    await db.commit()

    return ProcessReportResponse(
        message=f"Report {report_id} {action_taken} successfully",
        report_id=report_id,
        action_taken=action_taken,
    )


@router.get(
    "/users",
    response_model=dict,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
    },
)
async def search_users(
    query: str | None = Query(None, description="Search by ID, email, or phone"),
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Search users by ID, email, or phone (exact match per D-14)."""
    offset = (page - 1) * page_size

    # Build query based on search term
    if query:
        # Try parsing as int for ID search
        try:
            user_id = int(query)
            # Search by ID (exact match)
            count_result = await db.execute(
                select(func.count(User.id)).where(User.id == user_id)
            )
            total = count_result.scalar() or 0

            result = await db.execute(
                select(User)
                .where(User.id == user_id)
                .order_by(User.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )
        except ValueError:
            # Not an int, search email or phone (exact match per D-14)
            count_result = await db.execute(
                select(func.count(User.id)).where(
                    or_(User.email == query, User.phone == query)
                )
            )
            total = count_result.scalar() or 0

            result = await db.execute(
                select(User)
                .where(or_(User.email == query, User.phone == query))
                .order_by(User.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )
    else:
        # No query, return paginated list of all users
        count_result = await db.execute(select(func.count(User.id)))
        total = count_result.scalar() or 0

        result = await db.execute(
            select(User)
            .order_by(User.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )

    users = result.scalars().all()

    items = [
        UserManageResponse(
            id=user.id,
            display_name=user.display_name,
            email=user.email,
            phone=user.phone,
            created_at=user.created_at,
            is_active=user.is_active,
        )
        for user in users
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post(
    "/users/{user_id}/ban",
    response_model=UserManageResponse,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
        404: {"description": "User not found"},
        400: {"description": "User already banned"},
    },
)
async def ban_user(
    user_id: int,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> UserManageResponse:
    """Ban a user (set is_active=False)."""
    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=404,
            detail={"detail": "User not found", "code": "USER_NOT_FOUND"},
        )

    # Check if user is already banned
    if not user.is_active:
        raise HTTPException(
            status_code=400,
            detail={"detail": "User is already banned", "code": "USER_ALREADY_BANNED"},
        )

    # Ban user
    user.is_active = False

    # Create AdminLog
    admin_log = AdminLog(
        admin_id=current_user.id,
        action_type=AdminActionType.user_ban,
        target_type="user",
        target_id=user_id,
    )
    db.add(admin_log)

    await db.commit()
    await db.refresh(user)

    return UserManageResponse(
        id=user.id,
        display_name=user.display_name,
        email=user.email,
        phone=user.phone,
        created_at=user.created_at,
        is_active=user.is_active,
    )


@router.post(
    "/users/{user_id}/unban",
    response_model=UserManageResponse,
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
        404: {"description": "User not found"},
        400: {"description": "User is not banned"},
    },
)
async def unban_user(
    user_id: int,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db),
) -> UserManageResponse:
    """Unban a user (set is_active=True)."""
    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=404,
            detail={"detail": "User not found", "code": "USER_NOT_FOUND"},
        )

    # Check if user is currently banned
    if user.is_active:
        raise HTTPException(
            status_code=400,
            detail={"detail": "User is not banned", "code": "USER_NOT_BANNED"},
        )

    # Unban user
    user.is_active = True

    # Create AdminLog
    admin_log = AdminLog(
        admin_id=current_user.id,
        action_type=AdminActionType.user_unban,
        target_type="user",
        target_id=user_id,
    )
    db.add(admin_log)

    await db.commit()
    await db.refresh(user)

    return UserManageResponse(
        id=user.id,
        display_name=user.display_name,
        email=user.email,
        phone=user.phone,
        created_at=user.created_at,
        is_active=user.is_active,
    )
