"""API dependencies - authentication, database, rate limiting."""
from typing import Optional
from datetime import datetime
from fastapi import Depends, HTTPException, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.database import get_db
from app.core.security import hash_api_key
from app.core.config import settings
from app.models.organization import Organization
from app.models.api_key import APIKey


# Rate limiter
limiter = Limiter(key_func=get_remote_address)


async def get_api_key(
    x_api_key: str = Header(..., description="API Key for authentication"),
    db: AsyncSession = Depends(get_db),
) -> APIKey:
    """Validate API key and return the APIKey object."""
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key"
        )
    
    # Hash the provided key and look it up
    key_hash = hash_api_key(x_api_key)
    
    result = await db.execute(
        select(APIKey).where(
            APIKey.key_hash == key_hash,
            APIKey.is_active == True
        )
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key"
        )
    
    # Update last used timestamp
    api_key.last_used_at = datetime.utcnow()
    
    return api_key


async def get_current_org(
    api_key: APIKey = Depends(get_api_key),
    db: AsyncSession = Depends(get_db),
) -> Organization:
    """Get the organization for the current API key."""
    result = await db.execute(
        select(Organization).where(
            Organization.id == api_key.organization_id,
            Organization.is_active == True
        )
    )
    org = result.scalar_one_or_none()
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization not found or inactive"
        )
    
    return org


class RateLimitDep:
    """Rate limiting dependency based on API key settings."""
    
    async def __call__(
        self,
        request: Request,
        api_key: APIKey = Depends(get_api_key),
    ):
        # Rate limiting is handled by slowapi decorator
        # This dependency just ensures the key is valid
        return api_key
