"""Read-only Skill execution audit endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.api.response import ApiResponse
from app.application.plugin_service import PluginService

router = APIRouter(prefix="/skill-runs", tags=["skill-runs"])


def get_service() -> PluginService:
    from app.main import plugin_service

    return plugin_service


PluginServiceDependency = Annotated[PluginService, Depends(get_service)]


@router.get("", response_model=ApiResponse[list[dict[str, Any]]])
def list_skill_runs(
    service: PluginServiceDependency,
    limit: int = Query(default=100, ge=1, le=200),
) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_skill_runs(limit))
