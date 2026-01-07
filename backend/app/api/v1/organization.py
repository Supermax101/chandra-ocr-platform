"""Organization and usage endpoints."""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.api.deps import get_current_org
from app.models.organization import Organization
from app.models.job import Job
from app.models.usage import UsageRecord
from app.schemas.organization import OrganizationResponse, UsageResponse, DailyUsage

router = APIRouter(prefix="/org", tags=["Organization"])


@router.get("", response_model=OrganizationResponse)
async def get_organization(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Get organization information."""
    # Get job count
    job_count = await db.scalar(
        select(func.count()).select_from(Job).where(Job.organization_id == org.id)
    )
    
    # Get total pages processed
    pages_processed = await db.scalar(
        select(func.coalesce(func.sum(UsageRecord.pages_processed), 0))
        .where(UsageRecord.organization_id == org.id)
    )
    
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        is_active=org.is_active,
        created_at=org.created_at,
        total_jobs=job_count or 0,
        total_pages_processed=pages_processed or 0,
    )


@router.get("/usage", response_model=UsageResponse)
async def get_usage(
    days: int = Query(30, ge=1, le=365, description="Number of days to get usage for"),
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Get usage statistics for the organization."""
    period_end = datetime.utcnow()
    period_start = period_end - timedelta(days=days)
    
    # Get total stats
    totals = await db.execute(
        select(
            func.count(UsageRecord.id).label("total_jobs"),
            func.coalesce(func.sum(UsageRecord.pages_processed), 0).label("total_pages"),
            func.coalesce(func.sum(UsageRecord.processing_time_ms), 0).label("total_time"),
        )
        .where(
            UsageRecord.organization_id == org.id,
            UsageRecord.created_at >= period_start,
        )
    )
    total_row = totals.first()
    
    # Get daily breakdown
    daily_query = await db.execute(
        select(
            func.date(UsageRecord.created_at).label("date"),
            func.count(UsageRecord.id).label("jobs_count"),
            func.sum(UsageRecord.pages_processed).label("pages_processed"),
            func.sum(UsageRecord.processing_time_ms).label("processing_time_ms"),
        )
        .where(
            UsageRecord.organization_id == org.id,
            UsageRecord.created_at >= period_start,
        )
        .group_by(func.date(UsageRecord.created_at))
        .order_by(func.date(UsageRecord.created_at).desc())
    )
    daily_rows = daily_query.all()
    
    daily_usage = [
        DailyUsage(
            date=row.date,
            jobs_count=row.jobs_count,
            pages_processed=row.pages_processed or 0,
            processing_time_ms=row.processing_time_ms or 0,
        )
        for row in daily_rows
    ]
    
    return UsageResponse(
        organization_id=org.id,
        period_start=period_start,
        period_end=period_end,
        total_jobs=total_row.total_jobs if total_row else 0,
        total_pages_processed=total_row.total_pages if total_row else 0,
        total_processing_time_ms=total_row.total_time if total_row else 0,
        daily_usage=daily_usage,
    )
