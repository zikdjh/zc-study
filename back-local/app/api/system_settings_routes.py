"""Local runtime settings HTTP endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.system_settings_service import SystemSettingsService

router = APIRouter(prefix="/system-settings", tags=["system-settings"])


class SiliconFlowSettingRequest(BaseModel):
    api_key: str = Field(default="", max_length=512)


class SearchKeyRequest(BaseModel):
    label: str = Field(default="API Key", max_length=120)
    api_key: str = Field(min_length=1, max_length=8192)


class SearchProviderEnabledRequest(BaseModel):
    enabled: bool


class SearchKeyEnabledRequest(BaseModel):
    enabled: bool


class SearchTestRequest(BaseModel):
    query: str = Field(default="百度搜索测试", max_length=500)
    service_type: str | None = Field(default=None, max_length=64)
    image_base64: str | None = Field(default=None, max_length=8_000_000)


def get_service() -> SystemSettingsService:
    from app.main import system_settings_service

    return system_settings_service


@router.get("/siliconflow", response_model=ApiResponse[dict[str, Any]])
def get_siliconflow(service: SystemSettingsService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.get_siliconflow())


@router.put("/siliconflow", response_model=ApiResponse[dict[str, Any]])
def save_siliconflow(
    request: SiliconFlowSettingRequest,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.save_siliconflow(request.api_key), "SiliconFlow API Key 已保存")


@router.get("/search", response_model=ApiResponse[dict[str, Any]])
def get_search_configuration(service: SystemSettingsService = Depends(get_service)) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.get_search_configuration())


@router.patch("/search/{provider_code}", response_model=ApiResponse[dict[str, Any]])
def set_search_provider_enabled(
    provider_code: str,
    request: SearchProviderEnabledRequest,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.set_search_provider_enabled(provider_code.upper(), request.enabled)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "搜索服务状态已保存")


@router.post("/search/{provider_code}/keys", response_model=ApiResponse[dict[str, Any]])
def add_search_key(
    provider_code: str,
    request: SearchKeyRequest,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.add_search_key(provider_code.upper(), request.label, request.api_key)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "搜索 API Key 已保存")


@router.delete("/search/{provider_code}/keys/{key_id}", response_model=ApiResponse[dict[str, Any]])
def remove_search_key(
    provider_code: str,
    key_id: str,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.remove_search_key(provider_code.upper(), key_id)
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "搜索 API Key 已删除")


@router.patch("/search/{provider_code}/keys/{key_id}", response_model=ApiResponse[dict[str, Any]])
def set_search_key_enabled(
    provider_code: str,
    key_id: str,
    request: SearchKeyEnabledRequest,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.set_search_key_enabled(provider_code.upper(), key_id, request.enabled)
    except (KeyError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "搜索 API Key 状态已保存")


@router.post("/search/{provider_code}/test", response_model=ApiResponse[dict[str, Any]])
def test_search_provider(
    provider_code: str,
    request: SearchTestRequest,
    service: SystemSettingsService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.test_search(
            provider_code,
            request.query,
            request.service_type,
            request.image_base64,
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "搜索测试完成")
