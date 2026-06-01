"""Health and readiness endpoints for load balancer probes."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from backend.core.cache import get_redis
from backend.core.database import check_db_health

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    cache: str


@router.get("/health", response_model=HealthResponse)
async def health_check():
    db_ok = await check_db_health()
    try:
        redis = await get_redis()
        await redis.ping()
        redis_ok = True
    except Exception:
        redis_ok = False

    overall = "ok" if db_ok and redis_ok else "degraded"
    return HealthResponse(
        status=overall,
        version="1.0.0",
        database="ok" if db_ok else "error",
        cache="ok" if redis_ok else "error",
    )


@router.get("/ready")
async def readiness_probe():
    return {"ready": True}


@router.get("/live")
async def liveness_probe():
    return {"alive": True}
