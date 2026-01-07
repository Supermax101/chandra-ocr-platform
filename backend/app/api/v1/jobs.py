"""Job endpoints for OCR processing."""
import os
import uuid
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.config import settings
from app.api.deps import get_current_org, get_api_key
from app.models.organization import Organization
from app.models.api_key import APIKey
from app.models.job import Job, JobStatus
from app.schemas.job import JobResponse, JobListResponse
from app.services.storage_service import StorageService

router = APIRouter(prefix="/jobs", tags=["Jobs"])
storage = StorageService()


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    file: UploadFile = File(..., description="PDF file to process"),
    page_range: Optional[str] = Form(None, description="Page range, e.g., '1-5,7,9-12'"),
    output_format: str = Form("md", description="Output format: md, html, json, all"),
    include_images: bool = Form(True, description="Extract images from PDF"),
    webhook_url: Optional[str] = Form(None, description="Webhook URL for completion notification"),
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    api_key: APIKey = Depends(get_api_key),
):
    """
    Upload a PDF and create an OCR processing job.
    
    The job will be processed asynchronously. Use GET /jobs/{id} to check status.
    """
    # Validate file type
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported"
        )
    
    # Validate file size
    content = await file.read()
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb}MB"
        )
    
    # Validate output format
    valid_formats = ["md", "html", "json", "all"]
    if output_format not in valid_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid output format. Must be one of: {', '.join(valid_formats)}"
        )
    
    # Save uploaded file
    job_id = uuid.uuid4()
    input_path = await storage.save_upload(job_id, file.filename, content)
    
    # Create job record
    job = Job(
        id=job_id,
        organization_id=org.id,
        original_filename=file.filename,
        input_file_path=input_path,
        page_range=page_range,
        output_format=output_format,
        include_images=include_images,
        webhook_url=webhook_url,
        status=JobStatus.PENDING,
    )
    
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    # Queue the job for processing (Celery task)
    from app.workers.tasks import process_ocr_job
    process_ocr_job.delay(str(job.id), str(api_key.id))
    
    return job


@router.get("", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[JobStatus] = Query(None, description="Filter by status"),
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """List all jobs for the current organization."""
    # Build query
    query = select(Job).where(Job.organization_id == org.id)
    
    if status_filter:
        query = query.where(Job.status == status_filter)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get paginated results
    query = query.order_by(Job.created_at.desc())
    query = query.offset((page - 1) * limit).limit(limit)
    
    result = await db.execute(query)
    jobs = result.scalars().all()
    
    return {
        "success": True,
        "data": jobs,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit,
        }
    }


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Get details of a specific job."""
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.organization_id == org.id,
        )
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    return job


@router.get("/{job_id}/result")
async def get_job_result(
    job_id: uuid.UUID,
    format: str = Query("md", description="Output format: md, html, json"),
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Download the result of a completed job."""
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.organization_id == org.id,
        )
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job is not completed. Current status: {job.status.value}"
        )
    
    # Get the output file
    output_path = storage.get_output_path(job_id, format)
    
    if not os.path.exists(output_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Output file not found for format: {format}"
        )
    
    # Return file
    media_types = {
        "md": "text/markdown",
        "html": "text/html",
        "json": "application/json",
    }
    
    return FileResponse(
        output_path,
        media_type=media_types.get(format, "text/plain"),
        filename=f"{job.original_filename.rsplit('.', 1)[0]}.{format}"
    )


@router.delete("/{job_id}")
async def delete_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Cancel a pending job or delete a completed job."""
    result = await db.execute(
        select(Job).where(
            Job.id == job_id,
            Job.organization_id == org.id,
        )
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )
    
    # Cancel if pending/processing
    if job.status in [JobStatus.PENDING, JobStatus.PROCESSING]:
        job.status = JobStatus.CANCELLED
        await db.commit()
        return {"success": True, "message": "Job cancelled"}
    
    # Delete files and record for completed/failed jobs
    await storage.delete_job_files(job_id)
    await db.delete(job)
    await db.commit()
    
    return {"success": True, "message": "Job deleted"}
