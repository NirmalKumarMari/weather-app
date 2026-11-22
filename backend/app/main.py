"""FastAPI entrypoint. Run with:  uvicorn app.main:app --reload  (from backend/)"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import init_db
from .errors import register_error_handlers
from .routers import export, integrations, records, weather

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()  # create tables on first run, so no migration step is needed for a demo
    yield


settings = get_settings()
app = FastAPI(
    title="Traveler's Weather API",
    description="Weather lookups with CRUD, export and travel extras. Built for the PM Accelerator AI Engineer assessment by Nirmal Kumar Marimuthu.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_methods=["*"], allow_headers=["*"], expose_headers=["Content-Disposition"])
register_error_handlers(app)

for r in (weather.router, records.router, export.router, integrations.router):
    app.include_router(r)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok", "youtube_enabled": bool(settings.youtube_api_key.strip())}
