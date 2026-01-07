"""API Key management endpoints."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import generate_api_key
from app.api.deps import get_current_org
from app.models.organization import Organization
from app.models.api_key import APIKey
from app.schemas.api_key import APIKeyCreate, APIKeyResponse, APIKeyCreateResponse, APIKeyListResponse

router = APIRouter(prefix="/keys", tags=["API Keys"])


@router.post("", response_model=APIKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """
    Create a new API key for the organization.
    
    **Important**: The plain API key is only returned once. Store it securely.
    """
    # Generate the key
    plain_key, key_hash, key_prefix = generate_api_key()
    
    # Create the API key record
    api_key = APIKey(
        organization_id=org.id,
        name=key_data.name,
        key_hash=key_hash,
        key_prefix=key_prefix,
        rate_limit_per_minute=key_data.rate_limit_per_minute,
    )
    
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    
    return APIKeyCreateResponse(
        api_key=plain_key,
        key_info=APIKeyResponse.model_validate(api_key),
    )


@router.get("", response_model=APIKeyListResponse)
async def list_api_keys(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """List all API keys for the organization."""
    result = await db.execute(
        select(APIKey)
        .where(APIKey.organization_id == org.id)
        .order_by(APIKey.created_at.desc())
    )
    keys = result.scalars().all()
    
    return APIKeyListResponse(data=[APIKeyResponse.model_validate(k) for k in keys])


@router.delete("/{key_id}")
async def revoke_api_key(
    key_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    """Revoke (deactivate) an API key."""
    result = await db.execute(
        select(APIKey).where(
            APIKey.id == key_id,
            APIKey.organization_id == org.id,
        )
    )
    api_key = result.scalar_one_or_none()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    api_key.is_active = False
    await db.commit()
    
    return {"success": True, "message": "API key revoked"}
