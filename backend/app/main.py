from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin_routes, auth, checkins, insights, logs, plans
from app.core.config import get_config
from app.core.database import init_db
from app.services.scheduler import scheduler_service

config = get_config()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    if not config.debug:
        scheduler_service.start()
    yield
    if not config.debug:
        scheduler_service.shutdown()


app = FastAPI(
    title="ILAS - Intelligent Learning Accountability System",
    description="A modular agent-based system for tracking and maintaining consistent learning habits",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(logs.router, prefix="/api")
app.include_router(checkins.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(admin_routes.router, prefix="/api")

if config.debug:
    from app.admin import mount_admin
    mount_admin(app)


@app.get("/")
async def root():
    return {
        "name": "ILAS API",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
