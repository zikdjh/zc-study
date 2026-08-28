"""Plugin and Skill registry endpoints for the Local workspace."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.plugin_service import PluginService

router = APIRouter(prefix="/plugins", tags=["plugins"])


class PluginManifestRequest(BaseModel):
    manifest: dict[str, Any] = Field(default_factory=dict)


class PluginStatusRequest(BaseModel):
    enabled: bool


def get_service() -> PluginService:
    from app.main import plugin_service
    return plugin_service


@router.get("", response_model=ApiResponse[list[dict[str, Any]]])
def list_plugins(service: PluginService = Depends(get_service)) -> ApiResponse[list[dict[str, Any]]]:  # noqa: B008
    return ApiResponse.success(service.list_plugins())


@router.post("/validate", response_model=ApiResponse[dict[str, Any]])
def validate_manifest(request: PluginManifestRequest, service: PluginService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:  # noqa: B008
    try:
        result = service.validate(request.manifest)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "manifest valid")


@router.post("/install", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def install_manifest(request: PluginManifestRequest, service: PluginService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:  # noqa: B008
    try:
        result = service.install_manifest(request.manifest)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "manifest-only plugin installed and disabled")


@router.post("/install-package", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def install_package(
    package: UploadFile = File(...),  # noqa: B008
    service: PluginService = Depends(get_service),  # noqa: B008
) -> ApiResponse[dict[str, Any]]:
    try:
        payload = await package.read(service.package_store.MAX_ARCHIVE_BYTES + 1)
        result = service.install_zip(payload, package.filename or "plugin.zip")
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "plugin package installed and disabled")


@router.get("/{plugin_id}/skills", response_model=ApiResponse[list[dict[str, Any]]])
def list_plugin_skills(plugin_id: str, service: PluginService = Depends(get_service)) -> ApiResponse[list[dict[str, Any]]]:  # noqa: B008
    result = service.list_skills(plugin_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="plugin not found")
    return ApiResponse.success(result)


@router.get("/{plugin_id}/config-schema", response_model=ApiResponse[dict[str, Any]])
def get_config_schema(plugin_id: str, service: PluginService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:  # noqa: B008
    try:
        result = service.get_config_schema(plugin_id)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="plugin not found")
    return ApiResponse.success(result)


@router.patch("/{plugin_id}", response_model=ApiResponse[dict[str, Any]])
def set_plugin_status(plugin_id: str, request: PluginStatusRequest, service: PluginService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:  # noqa: B008
    result = service.set_status(plugin_id, request.enabled)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="plugin not found")
    return ApiResponse.success(result, "plugin status saved")


@router.delete("/{plugin_id}", response_model=ApiResponse[bool])
def delete_plugin(plugin_id: str, service: PluginService = Depends(get_service)) -> ApiResponse[bool]:  # noqa: B008
    if not service.delete(plugin_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="plugin not found")
    return ApiResponse.success(True, "plugin deleted")
