"""Theme configuration HTTP routes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.theme_service import ThemeService
from app.domain.entities.theme import ThemeConfiguration

router = APIRouter(prefix="/themes", tags=["themes"])


class ThemeSaveRequest(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=240)
    tokens: dict[str, str]
    background: dict[str, Any] = Field(default_factory=dict)


class ThemeResponse(BaseModel):
    id: str
    label: str
    description: str
    tokens: dict[str, str]
    background: dict[str, Any]
    created_at: datetime
    updated_at: datetime


def get_theme_service() -> ThemeService:
    from app.main import theme_service

    return theme_service


def to_response(theme: ThemeConfiguration) -> ThemeResponse:
    return ThemeResponse(
        id=theme.id,
        label=theme.label,
        description=theme.description,
        tokens=theme.tokens,
        background=theme.background,
        created_at=theme.created_at,
        updated_at=theme.updated_at,
    )


@router.get("", response_model=ApiResponse[list[ThemeResponse]])
def list_themes(service: ThemeService = Depends(get_theme_service)) -> ApiResponse[list[ThemeResponse]]:
    return ApiResponse.success([to_response(theme) for theme in service.list_themes()])


@router.put("/{theme_id}", response_model=ApiResponse[ThemeResponse])
def save_theme(
    theme_id: str,
    request: ThemeSaveRequest,
    service: ThemeService = Depends(get_theme_service),
) -> ApiResponse[ThemeResponse]:
    theme = service.save_theme(
        ThemeConfiguration(
            id=theme_id,
            label=request.label,
            description=request.description,
            tokens=request.tokens,
            background=request.background,
        )
    )
    return ApiResponse.success(to_response(theme), "theme saved")


@router.delete("/{theme_id}", response_model=ApiResponse[bool])
def delete_theme(
    theme_id: str,
    service: ThemeService = Depends(get_theme_service),
) -> ApiResponse[bool]:
    if not service.delete_theme(theme_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="theme not found")
    return ApiResponse.success(True, "theme deleted")
