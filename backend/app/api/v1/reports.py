"""Report API endpoints for capsule content policy violations."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.rate_limit import limiter

from app.api.deps.auth import get_current_user
from app.database import get_db
from app.models.capsule import Capsule
from app.models.report import Report, ReportStatus
from app.models.user import User
from app.schemas.report import ReportCreate, ReportListResponse, ReportResponse

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "",
    response_model=ReportResponse,
    status_code=201,
    responses={
        400: {"description": "Details required for OTHER reason"},
        401: {"description": "Not authenticated"},
        404: {"description": "Capsule not found"},
        422: {"description": "Invalid reason value"},
    },
)
@limiter.limit("10/minute")
async def create_report(
    request: Request,
    body: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Report a capsule for content policy violation. Per D-05, D-06."""
    # Verify capsule exists and is not deleted
    result = await db.execute(
        select(Capsule).where(
            Capsule.id == body.capsule_id,
            Capsule.is_deleted == False,
        )
    )
    capsule = result.scalar_one_or_none()
    if not capsule:
        raise HTTPException(
            status_code=404,
            detail={"detail": "Capsule not found", "code": "CAPSULE_NOT_FOUND"},
        )

    # Create report (D-08: multiple reports from same user allowed)
    report = Report(
        capsule_id=body.capsule_id,
        reporter_id=current_user.id,
        reason=body.reason.value,
        status=ReportStatus.pending,
    )

    # Add details if provided (required for OTHER reason - validated by schema)
    if body.details:
        report.reason = f"{body.reason.value}: {body.details}"

    db.add(report)
    await db.commit()
    await db.refresh(report)

    return ReportResponse(
        id=report.id,
        capsule_id=report.capsule_id,
        capsule_title=capsule.title,
        reporter_id=report.reporter_id,
        reason=body.reason.value,
        details=body.details,
        status=report.status.value,
        created_at=report.created_at,
    )


@router.get(
    "/my",
    response_model=ReportListResponse,
    responses={
        401: {"description": "Not authenticated"},
    },
)
async def list_my_reports(
    page: int = Query(1, ge=1, le=100, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """List current user's reports with status. Per D-07."""
    offset = (page - 1) * page_size

    # Count total
    count_result = await db.execute(
        select(func.count(Report.id)).where(Report.reporter_id == current_user.id)
    )
    total = count_result.scalar() or 0

    # Fetch page with capsule info
    result = await db.execute(
        select(Report)
        .options(selectinload(Report.capsule))
        .where(Report.reporter_id == current_user.id)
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
                reporter_id=report.reporter_id,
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
