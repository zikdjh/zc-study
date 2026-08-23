"""OCR infrastructure contract used by application workflows and agents."""

from __future__ import annotations

from typing import Protocol

from app.domain.entities.ocr import OcrRecognitionRequest, OcrRecognitionResult


class OcrRecognitionPort(Protocol):
    def recognize(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        request: OcrRecognitionRequest,
    ) -> OcrRecognitionResult: ...
