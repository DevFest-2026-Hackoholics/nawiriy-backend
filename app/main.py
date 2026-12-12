import uuid

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.aulas.interfaces.router import router as aulas_router
from app.lectura.infrastructure.gemma_client import gemma_lock
from app.lectura.interfaces.router import router as lectura_router
from app.shared.config import settings
from app.shared.database import Base, engine
from app.shared.errors import ApiError, api_error_handler, unhandled_exception_handler

# Crea las tablas si no existen (suficiente para un MVP de hackathon; sin Alembic)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Lee Conmigo — Backend Central", version=settings.api_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.allowed_origins] if settings.allowed_origins != "*" else ["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(aulas_router, prefix="/api/v1")
app.include_router(lectura_router, prefix="/api/v1")


@app.get("/api/v1/health")
def health():
    model_loaded = True
    busy = gemma_lock.locked()
    try:
        resp = httpx.get(f"{settings.gemma_service_url}/", timeout=5)
        data = resp.json()
        model_loaded = data.get("status") == "online"
        status = "ok" if model_loaded else "loading"
    except Exception:
        status = "loading"
        model_loaded = False

    return {
        "request_id": str(uuid.uuid4()),
        "status": status,
        "api_version": settings.api_version,
        "model_id": settings.gemma_model_id,
        "model_loaded": model_loaded,
        "max_audio_seconds": settings.max_audio_seconds,
        "min_audio_seconds": settings.min_audio_seconds,
        "max_file_mb": settings.max_file_mb,
        "accepted_formats": ["wav", "webm", "ogg", "mp3", "m4a", "mp4"],
        "busy": busy,
    }
