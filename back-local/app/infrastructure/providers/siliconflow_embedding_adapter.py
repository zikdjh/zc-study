"""SiliconFlow adapter for the fixed BGE-M3 embedding model."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SiliconFlowEmbeddingAdapter:
    def embed(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        texts: Sequence[str],
        dimensions: int = 1024,
    ) -> list[list[float]]:
        values = [str(text).strip() for text in texts]
        if not values or any(not text for text in values):
            raise ValueError("embedding 输入不能为空")
        if dimensions != 1024:
            raise ValueError("本地资源索引固定使用 1024 维")
        # SiliconFlow only accepts ``dimensions`` for Qwen3 embedding models;
        # BGE-M3 has a fixed 1024-dimensional output and rejects the field.
        payload = self._post(
            f"{base_url.rstrip('/')}/embeddings",
            api_key,
            {"model": model_id, "input": values},
        )
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            raise TypeError("embedding 服务未返回 data")
        ordered = sorted(
            (item for item in data if isinstance(item, dict)),
            key=lambda item: int(item.get("index", 0)),
        )
        vectors = [item.get("embedding") for item in ordered]
        if len(vectors) != len(values) or any(not isinstance(vector, list) for vector in vectors):
            raise RuntimeError("embedding 服务返回的向量数量或格式无效")
        if any(len(vector) != dimensions for vector in vectors):
            raise RuntimeError("embedding 服务返回的向量维度不是 1024")
        return [[float(value) for value in vector] for vector in vectors]

    @staticmethod
    def _post(url: str, api_key: str, body: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=90) as response:
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:1000]
            raise RuntimeError(f"embedding 服务返回 HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"embedding 服务调用失败: {error}") from error
        if not isinstance(payload, dict):
            raise TypeError("embedding 服务返回格式无效")
        return payload
