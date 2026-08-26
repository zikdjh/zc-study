"""SiliconFlow adapter for the fixed BGE reranker model."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SiliconFlowRerankerAdapter:
    def rerank(
        self,
        *,
        base_url: str,
        model_id: str,
        api_key: str,
        query: str,
        documents: Sequence[str],
        top_n: int | None = None,
    ) -> list[dict[str, Any]]:
        values = [str(document) for document in documents]
        if not query.strip() or not values:
            return []
        payload = self._post(
            f"{base_url.rstrip('/')}/rerank",
            api_key,
            {
                "model": model_id,
                "query": query.strip(),
                "documents": values,
                "top_n": top_n or len(values),
                "return_documents": False,
            },
        )
        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list):
            raise TypeError("rerank 服务未返回 results")
        normalized: list[dict[str, Any]] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            index = item.get("index")
            score = item.get("relevance_score", item.get("score"))
            if isinstance(index, int) and 0 <= index < len(values):
                normalized.append({"index": index, "score": float(score or 0), "document": values[index]})
        return normalized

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
            raise RuntimeError(f"rerank 服务返回 HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"rerank 服务调用失败: {error}") from error
        if not isinstance(payload, dict):
            raise TypeError("rerank 服务返回格式无效")
        return payload
