"""OCR tool endpoints for images and document-extracted images."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.ocr_tool_service import OcrToolService

router = APIRouter(prefix="/ocr", tags=["ocr-tool"])


class OcrRecognizeRequest(BaseModel):
    configurationId: str | None = None
    sources: list[str] = Field(min_length=1, max_length=32)
    mode: str = Field(default="TEXT", pattern="^(TEXT|MARKDOWN)$")
    prompt: str | None = Field(default=None, max_length=4000)


def get_service() -> OcrToolService:
    from app.main import ocr_tool_service

    return ocr_tool_service


@router.post("/recognize", response_model=ApiResponse[dict[str, Any]])
def recognize(
    request: OcrRecognizeRequest,
    service: OcrToolService = Depends(get_service),
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.recognize(
            request.sources,
            request.configurationId,
            request.mode,
            request.prompt,
        )
    except LookupError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error
    return ApiResponse.success(result, "OCR recognition completed")
