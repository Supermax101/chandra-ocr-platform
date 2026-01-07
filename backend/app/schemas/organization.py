"""Organization and usage schemas."""
from typing import List, Optional
from datetime import datetime, date
from uuid import UUID
from pydantic import BaseModel


class OrganizationResponse(BaseModel):
    """Schema for organization response."""
    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    total_jobs: int = 0
    total_pages_processed: int = 0
    
    class Config:
        from_attributes = True


class DailyUsage(BaseModel):
    """Daily usage statistics."""
    date: date
    jobs_count: int
    pages_processed: int
    processing_time_ms: int


class UsageResponse(BaseModel):
    """Schema for usage statistics response."""
    success: bool = True
    organization_id: UUID
    period_start: datetime
    period_end: datetime
    total_jobs: int
    total_pages_processed: int
    total_processing_time_ms: int
    daily_usage: List[DailyUsage]
