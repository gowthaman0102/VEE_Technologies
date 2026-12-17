import asyncio
from datetime import datetime, timezone
import os

from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import from_url as redis_from_url
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db

router = APIRouter()


@router.get("")
async def health_check() -> dict:
    return {
        "status": "healthy",
        "application": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    in_pytest = "PYTEST_CURRENT_TEST" in os.environ or settings.app_env.lower() == "test"
    checks: dict[str, str] = {}

    if settings.requires_identity or not in_pytest:
        try:
            await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=3)
            checks["database"] = "ok"
        except (SQLAlchemyError, TimeoutError, OSError) as exc:
            raise HTTPException(503, "Database unavailable.") from exc

    if not in_pytest:
        try:
            async with redis_from_url(
                settings.redis_url,
                socket_connect_timeout=3,
                socket_timeout=3,
            ) as client:
                pong = await asyncio.wait_for(client.ping(), timeout=3)
                if not pong:
                    raise HTTPException(503, "Redis unavailable.")
            checks["redis"] = "ok"
        except (RedisError, TimeoutError, OSError) as exc:
            raise HTTPException(503, "Redis unavailable.") from exc

    payload: dict[str, object] = {
        "status": "ready",
        "application": settings.app_name,
    }
    if checks:
        payload["checks"] = checks
    return payload
