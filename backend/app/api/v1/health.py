"""Health check endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import redis.asyncio as redis

from app.core.database import get_db
from app.core.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Basic health check."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.environment,
    }


@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness check - verifies database and Redis connectivity."""
    status_checks = {
        "database": "unknown",
        "redis": "unknown",
    }
    
    # Check database
    try:
        await db.execute(text("SELECT 1"))
        status_checks["database"] = "healthy"
    except Exception as e:
        status_checks["database"] = f"unhealthy: {str(e)}"
    
    # Check Redis
    try:
        r = redis.from_url(settings.redis_url)
        await r.ping()
        await r.close()
        status_checks["redis"] = "healthy"
    except Exception as e:
        status_checks["redis"] = f"unhealthy: {str(e)}"
    
    all_healthy = all(v == "healthy" for v in status_checks.values())
    
    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": status_checks,
    }
