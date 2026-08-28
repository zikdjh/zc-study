"""Read-only Skill execution audit endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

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


@router.get("/{run_id}", response_model=ApiResponse[dict[str, Any]])
def get_skill_run(run_id: str, service: PluginServiceDependency) -> ApiResponse[dict[str, Any]]:
    result = service.get_skill_run(run_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="skill run not found")
    return ApiResponse.success(result)
