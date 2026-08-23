"""Application service exposing OCR as an internal tool capability."""

from __future__ import annotations

from typing import Any

from app.domain.entities.ocr import OcrMode, OcrRecognitionRequest
from app.domain.ports.ocr_recognition import OcrRecognitionPort
from app.infrastructure.persistence.repositories.model_configuration_repository import (
    ModelConfigurationRepository,
)
from app.infrastructure.security import SecretCipher
from app.application.system_settings_service import SystemSettingsService

OCR_MODELS = (
    ("PaddlePaddle/PaddleOCR-VL-1.5", "https://api.siliconflow.cn/v1"),
    ("deepseek-ai/DeepSeek-OCR", "https://api.siliconflow.cn/v1"),
)


class OcrToolService:
    def __init__(
        self,
        repository: ModelConfigurationRepository,
        cipher: SecretCipher,
        adapter: OcrRecognitionPort,
        system_settings: SystemSettingsService,
    ) -> None:
        self.repository = repository
        self.cipher = cipher
        self.adapter = adapter
        self.system_settings = system_settings

    def recognize(
        self,
        sources: list[str],
        configuration_id: str | None = None,
        mode: str = "TEXT",
        prompt: str | None = None,
    ) -> dict[str, Any]:
        api_key = self.system_settings.get_siliconflow_api_key()
        if not api_key:
            raise ValueError("其它配置中尚未设置硅基流动 API Key")
        request = OcrRecognitionRequest(
            sources=tuple(source.strip() for source in sources),
            mode=OcrMode(mode),
            prompt=prompt,
        )
        failures: list[str] = []
        for model_id, base_url in OCR_MODELS:
            try:
                result = self.adapter.recognize(
                    base_url=base_url,
                    model_id=model_id,
                    api_key=api_key,
                    request=request,
                )
                return {
                    "configurationId": None,
                    "modelId": result.model_id,
                    "text": result.text,
                    "sourceCount": result.source_count,
                    "metadata": {**result.metadata, "fallback": bool(failures), "attempts": len(failures) + 1},
                }
            except (RuntimeError, ValueError) as error:
                failures.append(f"{model_id}: {error}")
        raise RuntimeError("OCR 模型调用失败，已尝试 PaddleOCR-VL 1.5 和 DeepSeek-OCR")
