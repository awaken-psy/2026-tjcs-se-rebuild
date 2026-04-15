"""Admin API endpoints for administrative functions."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth import get_current_user, require_role
from app.database import get_db
from app.models.admin_log import AdminActionType, AdminLog
from app.models.capsule import Capsule
from app.models.report import Report, ReportStatus
from app.models.user import User, UserRole
from app.schemas.admin import ProcessReportAction, ProcessReportRequest, ProcessReportResponse
from app.schemas.report import ReportListResponse, ReportResponse
from app.services.push import get_push_service

router = APIRouter(prefix="/admin", tags=["admin"])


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
