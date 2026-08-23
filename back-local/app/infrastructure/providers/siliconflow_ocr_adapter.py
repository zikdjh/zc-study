"""SiliconFlow multimodal adapter used only by the OCR tool port."""

from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.domain.entities.ocr import OcrMode, OcrRecognitionRequest, OcrRecognitionResult

ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".pdf"}


class SiliconFlowOcrAdapter:
    def recognize(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        request: OcrRecognitionRequest,
    ) -> OcrRecognitionResult:
        content: list[dict[str, Any]] = []
        for source in request.sources:
            source_url, media_type = self._source_url(source)
            if media_type == "application/pdf" and model_id != "deepseek-ai/DeepSeek-OCR":
                raise ValueError("当前仅 DeepSeek-OCR 支持直接读取 PDF；请先提取文档图片")
            content.append(
                {"type": "image_url", "image_url": {"url": source_url, "detail": "high"}}
            )
        content.append({"type": "text", "text": self._prompt(request.mode, request.prompt)})
        body = {
            "model": model_id,
            "messages": [{"role": "user", "content": content}],
            "max_tokens": 8192,
            "stream": False,
        }
        http_request = Request(
            f"{base_url.rstrip('/')}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=120) as response:  # noqa: S310 - configured provider URL
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:1000]
            raise RuntimeError(f"OCR 服务返回 HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"OCR 服务调用失败: {error}") from error
        text = self._response_text(payload)
        if not text:
            raise RuntimeError("OCR 服务已响应，但没有返回可识别文字")
        usage = payload.get("usage") if isinstance(payload, dict) else None
        return OcrRecognitionResult(
            model_id=model_id,
            text=text,
            source_count=len(request.sources),
            metadata={"usage": usage or {}, "mode": request.mode.value},
        )

    @staticmethod
    def _source_url(source: str) -> tuple[str, str]:
        if source.startswith(("http://", "https://")):
            return source, "remote"
        if source.startswith("data:"):
            media_type = source[5:].split(";", 1)[0].lower()
            return source, media_type
        path = Path(source).expanduser().resolve()
        if not path.is_file():
            raise ValueError(f"OCR 输入文件不存在: {path}")
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            raise ValueError(f"OCR 不支持该文件格式: {path.suffix or '未知'}")
        media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{media_type};base64,{encoded}", media_type

    @staticmethod
    def _prompt(mode: OcrMode, custom_prompt: str | None) -> str:
        if custom_prompt:
            return custom_prompt.strip()
        if mode == OcrMode.MARKDOWN:
            return "Extract all visible text and reconstruct the document as clean Markdown. Preserve headings, lists, tables, formulas, and reading order. Return only the Markdown."
        return "Extract all visible text accurately. Preserve natural reading order and paragraph breaks. Return only the recognized text."

    @staticmethod
    def _response_text(payload: Any) -> str:
        if not isinstance(payload, dict):
            return ""
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            return ""
        content = choices[0].get("message", {}).get("content")
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            return "\n".join(
                str(item.get("text", "")).strip()
                for item in content
                if isinstance(item, dict) and item.get("text")
            ).strip()
        return ""
