"""API Key schemas."""
from typing import Optional, List
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class APIKeyCreate(BaseModel):
    """Schema for creating a new API key."""
    name: str = Field(..., min_length=1, max_length=255, description="Name for the API key")
    rate_limit_per_minute: int = Field(default=60, ge=1, le=1000, description="Rate limit per minute")


class APIKeyResponse(BaseModel):
    """Schema for API key response (without the actual key)."""
    id: UUID
    name: str
    key_prefix: str
    rate_limit_per_minute: int
    is_active: bool
    created_at: datetime
    last_used_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class APIKeyCreateResponse(BaseModel):
    """Schema for API key creation response (includes the plain key once)."""
    success: bool = True
    message: str = "API key created successfully. Store it securely - it won't be shown again."
    api_key: str  # Plain key - only shown once
    key_info: APIKeyResponse


class APIKeyListResponse(BaseModel):
    """Schema for API key list response."""
    success: bool = True
    data: List[APIKeyResponse]
