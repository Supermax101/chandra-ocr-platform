"""Main API v1 router."""
from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.keys import router as keys_router
from app.api.v1.organization import router as org_router

api_router = APIRouter()

# Health checks (no auth required)
api_router.include_router(health_router)

# Authenticated routes
api_router.include_router(jobs_router)
api_router.include_router(keys_router)
api_router.include_router(org_router)
