"""FastAPI application factory and lifespan hooks."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    routes_accounts,
    routes_auth,
    routes_chat,
    routes_contests,
    routes_dashboard,
    routes_goals,
    routes_health,
    routes_profile,
    routes_roadmap,
    routes_sheets,
    routes_tasks,
)
from app.core.config import get_settings
from app.core.database import init_db
from app.workers.tasks import local_daily_scheduler_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    await init_db()

    scheduler_task: asyncio.Task[None] | None = None
    if not settings.REDIS_URL and settings.USE_LOCAL_SCHEDULER:
        scheduler_task = asyncio.create_task(local_daily_scheduler_loop())

    try:
        yield
    finally:
        if scheduler_task is not None:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_V1_PREFIX
    app.include_router(routes_health.router, prefix=prefix)
    app.include_router(routes_auth.router, prefix=prefix)
    app.include_router(routes_accounts.router, prefix=prefix)
    app.include_router(routes_chat.router, prefix=prefix)
    app.include_router(routes_dashboard.router, prefix=prefix)
    app.include_router(routes_contests.router, prefix=prefix)
    app.include_router(routes_goals.router, prefix=prefix)
    app.include_router(routes_profile.router, prefix=prefix)
    app.include_router(routes_roadmap.router, prefix=prefix)
    app.include_router(routes_sheets.router, prefix=prefix)
    app.include_router(routes_tasks.router, prefix=prefix)
    return app


app = create_app()
