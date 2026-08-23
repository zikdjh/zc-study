"""Application service for one-key-per-model configurations."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.infrastructure.persistence.repositories.model_configuration_repository import (
    ModelConfigurationRepository,
)
from app.infrastructure.security import SecretCipher


class ModelConfigurationService:
    def __init__(self, repository: ModelConfigurationRepository, cipher: SecretCipher) -> None:
        self.repository = repository
        self.cipher = cipher

    def list_models(self, category: str | None = None) -> list[dict[str, Any]]:
        return [self.to_dict(model) for model in self.repository.list_all(category)]

    def save_model(
        self, payload: dict[str, Any], configuration_id: str | None = None
    ) -> dict[str, Any]:
        existing = self.repository.get(configuration_id) if configuration_id else None
        api_key = payload.pop("api_key", None)
        payload["api_key_cipher"] = (
            self.cipher.encrypt(api_key) if api_key else existing.api_key_cipher if existing else None
        )
        return self.to_dict(self.repository.save(payload, configuration_id))

    def delete_model(self, configuration_id: str) -> bool:
        return self.repository.delete(configuration_id)

    def test_model(self, configuration_id: str) -> dict[str, Any]:
        """Send the fixed ``hi`` probe and judge availability from the provider status code."""
        model = self.repository.get(configuration_id)
        if model is None:
            return {"ok": False, "message": "model not found"}
        if not model.enabled:
            return {"ok": False, "message": "模型已停用，请先启用后再测试"}
        if not model.api_key_cipher:
            return {"ok": False, "message": "未配置 API Key"}
        try:
            api_key = self.cipher.decrypt(model.api_key_cipher)
            url, headers, body = self._test_request(model, api_key, "hi")
            request = Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={**headers, "Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=15) as response:  # noqa: S310 - configured provider URL
                raw = response.read().decode("utf-8", errors="replace")
            status_code = int(response.status)
            try:
                payload = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                payload = {}
            return {
                "ok": 200 <= status_code < 300,
                "message": "模型调用成功" if 200 <= status_code < 300 else f"服务返回 HTTP {status_code}",
                "status": status_code,
                "preview": self._preview(payload) if payload else (raw[:240] or "请求已返回"),
            }
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:500]
            return {"ok": False, "message": f"服务返回 HTTP {error.code}", "status": error.code, "detail": detail}
        except (URLError, TimeoutError, ValueError, OSError) as error:
            return {"ok": False, "message": f"模型调用失败：{error}"}
        except Exception:
            return {"ok": False, "message": "模型调用失败，请检查接口地址、模型 ID 和 API Key"}

    @staticmethod
    def _test_request(model: Any, api_key: str, prompt: str) -> tuple[str, dict[str, str], dict[str, Any]]:
        base_url = model.base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {api_key}"}
        if model.protocol == "ANTHROPIC":
            return (
                f"{base_url}/v1/messages" if not base_url.endswith("/v1") else f"{base_url}/messages",
                {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                {"model": model.model_id, "max_tokens": 16, "messages": [{"role": "user", "content": prompt}]},
            )
        if model.protocol == "GEMINI":
            return (
                f"{base_url}/v1beta/models/{model.model_id}:generateContent?key={api_key}",
                {},
                {"contents": [{"parts": [{"text": prompt}]}]},
            )
        if model.category == "EMBEDDING":
            return f"{base_url}/embeddings", headers, {"model": model.model_id, "input": [prompt]}
        if model.category == "RERANKER":
            return f"{base_url}/rerank", headers, {"model": model.model_id, "query": prompt, "documents": ["model availability probe"], "top_n": 1, "return_documents": False}
        if model.protocol not in {"ANTHROPIC", "OPENAI", "GEMINI"}:
            raise ValueError("当前 Adapter 尚未注册可用性测试实现")
        if model.api_format == "RESPONSES":
            return f"{base_url}/responses", headers, {"model": model.model_id, "input": prompt, "max_output_tokens": 16}
        return f"{base_url}/chat/completions", headers, {"model": model.model_id, "messages": [{"role": "user", "content": prompt}], "max_tokens": 16}

    @staticmethod
    def _preview(payload: Any) -> str:
        if isinstance(payload, dict):
            for key in ("output_text", "response", "text"):
                if payload.get(key):
                    return str(payload[key])[:240]
            choices = payload.get("choices")
            if choices and isinstance(choices, list):
                message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
                return str(message.get("content") or choices[0].get("text") or "")[:240]
            content = payload.get("content")
            if content and isinstance(content, list) and isinstance(content[0], dict):
                return str(content[0].get("text") or "请求已返回")[:240]
            candidates = payload.get("candidates")
            if candidates and isinstance(candidates, list) and isinstance(candidates[0], dict):
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts and isinstance(parts[0], dict):
                    return str(parts[0].get("text") or "请求已返回")[:240]
        return "请求已返回"

    def to_dict(self, model: Any) -> dict[str, Any]:
        plain_key = self.cipher.decrypt(model.api_key_cipher) if model.api_key_cipher else None
        return {
            "id": model.id,
            "name": model.name,
            "category": model.category,
            "adapterId": model.adapter_id,
            "protocol": model.protocol,
            "apiFormat": model.api_format,
            "contextWindow": model.context_window,
            "compressionContextWindow": model.compression_context_window,
            "maxDimension": model.max_dimension,
            "supportsImages": model.supports_images,
            "baseUrl": model.base_url,
            "modelId": model.model_id,
            "enabled": model.enabled,
            "keyConfigured": bool(model.api_key_cipher),
            "apiKeyMasked": self.cipher.mask(plain_key),
            "createdAt": model.created_at,
            "updatedAt": model.updated_at,
        }
