"""Model instance configuration endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, model_validator

from app.api.response import ApiResponse
from app.application.model_configuration_service import ModelConfigurationService
from app.domain.model_catalog import FIXED_MODEL_CATALOG

router = APIRouter(prefix="/model-configurations", tags=["model-configurations"])


class ModelConfigurationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(pattern="^(LLM|IMAGE|VIDEO|EMBEDDING|RERANKER|OCR)$")
    adapterId: str = Field(min_length=1, max_length=80)
    protocol: str | None = Field(default=None, max_length=24)
    apiFormat: str | None = Field(default=None, pattern="^(RESPONSES|CHAT_COMPLETIONS)$")
    contextWindow: int | None = Field(default=None, ge=1024, le=10_000_000)
    compressionContextWindow: int | None = Field(default=None, ge=1024, le=10_000_000)
    maxDimension: int | None = Field(default=None, ge=1, le=1_000_000)
    supportsImages: bool = False
    baseUrl: str = Field(min_length=1, max_length=1024)
    modelId: str = Field(min_length=1, max_length=240)
    apiKey: str | None = Field(default=None, max_length=8192)
    enabled: bool = True

    @model_validator(mode="after")
    def validate_api_format(self) -> "ModelConfigurationRequest":
        if self.category != "LLM":
            fixed = FIXED_MODEL_CATALOG.get(self.adapterId)
            if fixed is None or fixed["category"] != self.category:
                raise ValueError("非 LLM 模型必须使用已注册的固定模型实现")
            self.name = str(fixed["name"])
            self.baseUrl = str(fixed["base_url"])
            self.modelId = str(fixed["model_id"])
            self.protocol = None
            self.apiFormat = None
            self.contextWindow = None
            self.compressionContextWindow = None
            self.maxDimension = fixed["max_dimension"] if isinstance(fixed["max_dimension"], int) else None
            self.supportsImages = False
        if self.protocol == "OPENAI" and self.apiFormat is None:
            raise ValueError("OpenAI models must select Responses or Chat Completions")
        if self.protocol != "OPENAI" and self.apiFormat is not None:
            raise ValueError("apiFormat is only supported by OpenAI models")
        if self.category == "LLM":
            if self.contextWindow is None or self.compressionContextWindow is None:
                raise ValueError("LLM models must configure context windows")
            if self.compressionContextWindow >= self.contextWindow:
                raise ValueError("compression context window must be smaller than context window")
        elif self.contextWindow is not None or self.compressionContextWindow is not None:
            raise ValueError("context windows are only supported by LLM models")
        if self.category == "EMBEDDING":
            if self.maxDimension is None:
                raise ValueError("embedding models must configure a maximum dimension")
        elif self.maxDimension is not None:
            raise ValueError("maximum dimension is only supported by embedding models")
        if self.category != "LLM" and self.supportsImages:
            raise ValueError("image support is only configurable for LLM models")
        return self


class ModelTestRequest(BaseModel):
    """Kept as an object for API compatibility; the test probe is always ``hi``."""

    pass


def get_service() -> ModelConfigurationService:
    from app.main import model_configuration_service

    return model_configuration_service


def request_values(request: ModelConfigurationRequest) -> dict[str, Any]:
    return {
        "name": request.name.strip(),
        "category": request.category,
        "adapter_id": request.adapterId,
        "protocol": request.protocol,
        "api_format": request.apiFormat,
        "context_window": request.contextWindow,
        "compression_context_window": request.compressionContextWindow,
        "max_dimension": request.maxDimension,
        "supports_images": request.supportsImages,
        "base_url": request.baseUrl.strip(),
        "model_id": request.modelId.strip(),
        "api_key": request.apiKey.strip() if request.apiKey else None,
        "enabled": request.enabled,
    }


@router.get("", response_model=ApiResponse[list[dict[str, Any]]])
def list_models(
    category: str | None = Query(default=None),
    service: ModelConfigurationService = Depends(get_service),
) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_models(category))


@router.post("", response_model=ApiResponse[dict[str, Any]], status_code=status.HTTP_201_CREATED)
def create_model(
    request: ModelConfigurationRequest,
    service: ModelConfigurationService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    return ApiResponse.success(service.save_model(request_values(request)), "model created")


@router.put("/{configuration_id}", response_model=ApiResponse[dict[str, Any]])
def update_model(
    configuration_id: str,
    request: ModelConfigurationRequest,
    service: ModelConfigurationService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    if service.repository.get(configuration_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="model not found")
    return ApiResponse.success(
        service.save_model(request_values(request), configuration_id), "model updated"
    )


@router.delete("/{configuration_id}", response_model=ApiResponse[bool])
def delete_model(
    configuration_id: str,
    service: ModelConfigurationService = Depends(get_service),
) -> ApiResponse[bool]:
    if not service.delete_model(configuration_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="model not found")
    return ApiResponse.success(True, "model deleted")


@router.post("/{configuration_id}/test", response_model=ApiResponse[dict[str, Any]])
def test_model(
    configuration_id: str,
    request: ModelTestRequest,
    service: ModelConfigurationService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    result = service.test_model(configuration_id)
    if not result.get("ok") and result.get("message") == "model not found":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="model not found")
    return ApiResponse.success(result, result.get("message", "model tested"))
