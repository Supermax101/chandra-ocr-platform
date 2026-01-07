"""Job-related schemas."""
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl

from app.models.job import JobStatus


class JobCreate(BaseModel):
    """Schema for creating a new job."""
    page_range: Optional[str] = Field(None, description="Page range to process, e.g., '1-5,7,9-12'")
    output_format: str = Field(default="md", description="Output format: md, html, json, or all")
    include_images: bool = Field(default=True, description="Whether to extract images")
    webhook_url: Optional[HttpUrl] = Field(None, description="Webhook URL for completion notification")


class JobResponse(BaseModel):
    """Schema for job response."""
    id: UUID
    status: JobStatus
    original_filename: str
    page_count: Optional[int]
    pages_processed: int
    page_range: Optional[str]
    output_format: str
    include_images: bool
    error_message: Optional[str]
    webhook_url: Optional[str]
    webhook_sent: bool
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    processing_time_ms: Optional[int]
    
    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    """Schema for job list response."""
    success: bool = True
    data: List[JobResponse]
    pagination: dict


class JobResultResponse(BaseModel):
    """Schema for job result download."""
    job_id: UUID
    status: JobStatus
    output_format: str
    content: Optional[str] = None
    download_url: Optional[str] = None
