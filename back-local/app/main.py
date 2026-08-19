"""FastAPI entry point for the Local backend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.response import ApiResponse
from app.api.theme_routes import router as theme_router
from app.application.theme_service import ThemeService
from app.infrastructure.persistence.database import create_session_factory, create_sqlite_engine
from app.infrastructure.persistence.models.theme import ThemeConfigurationModel
from app.infrastructure.persistence.repositories.theme_repository import SqliteThemeRepository

engine = create_sqlite_engine()
ThemeConfigurationModel.__table__.create(engine, checkfirst=True)
theme_service = ThemeService(SqliteThemeRepository(create_session_factory(engine)))

app = FastAPI(title="Agent Lab Local API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3001", "http://localhost:3001"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(theme_router, prefix="/api")


@app.get("/api/health", response_model=ApiResponse[dict[str, str]])
def health() -> ApiResponse[dict[str, str]]:
    return ApiResponse.success({"status": "ok", "version": "0.1.0"})
