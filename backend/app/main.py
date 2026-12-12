import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI
from app.core.access import authorize
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.celery_app import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


def _trigger_startup_catchup() -> None:
    for task_name in ("ingestion.catch_up", "reports.catch_up_missed"):
        try:
            celery_app.send_task(task_name)
        except Exception:
            logger.warning(
                "Startup enqueue skipped for %s; task queue unavailable",
                task_name,
                exc_info=True,
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.started_at = datetime.now(timezone.utc)
    print(f"{settings.app_name} started.")
    startup_task = None
    if settings.app_env != "test" and "PYTEST_CURRENT_TEST" not in os.environ:
        startup_task = asyncio.create_task(asyncio.to_thread(_trigger_startup_catchup))
    try:
        yield
    finally:
        if startup_task is not None and not startup_task.done():
            startup_task.cancel()
        print(f"{settings.app_name} stopped.")


app = FastAPI(
    title=settings.app_name,
    description="Real-time AI-powered media monitoring and crisis intelligence API.",
    version="0.1.0",
    debug=settings.debug and not settings.requires_identity,
    docs_url=None if settings.requires_identity else "/docs",
    redoc_url=None if settings.requires_identity else "/redoc",
    openapi_url=None if settings.requires_identity else "/openapi.json",
    lifespan=lifespan,
)

cors_origins = [
    *([] if settings.requires_identity else ["http://localhost:3000", "http://127.0.0.1:3000"]),
    *(
        origin.strip()
        for origin in settings.cors_origins.split(",")
        if origin.strip()
    ),
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    api_router,
    prefix="/api/v1",
    dependencies=[Depends(authorize)],
)


@app.get("/", tags=["System"])
async def root() -> dict:
    return {
        "application": settings.app_name,
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
