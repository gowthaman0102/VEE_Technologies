from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
import asyncio

from app.core.config import settings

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
    if settings.requires_identity:
        try:
            await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=3)
        except (SQLAlchemyError, TimeoutError, OSError) as exc:
            raise HTTPException(503, "Database unavailable.") from exc
    return {
        "status": "ready",
        "application": settings.app_name,
    }
