"""Catalog of non-LLM models that are implemented and maintained by Local."""

from __future__ import annotations

from typing import Final


FIXED_MODEL_CATALOG: Final[dict[str, dict[str, object]]] = {
    "siliconflow-bge-m3": {
        "category": "EMBEDDING",
        "name": "硅基流动 BGE-M3",
        "base_url": "https://api.siliconflow.cn/v1",
        "model_id": "BAAI/bge-m3",
        "max_dimension": 1024,
    },
    "siliconflow-bge-reranker-v2-m3": {
        "category": "RERANKER",
        "name": "硅基流动 BGE Reranker V2 M3",
        "base_url": "https://api.siliconflow.cn/v1",
        "model_id": "BAAI/bge-reranker-v2-m3",
        "max_dimension": None,
    },
    "siliconflow-paddleocr-vl-1-5": {
        "category": "OCR",
        "name": "硅基流动 PaddleOCR-VL 1.5",
        "base_url": "https://api.siliconflow.cn/v1",
        "model_id": "PaddlePaddle/PaddleOCR-VL-1.5",
        "max_dimension": None,
    },
    "siliconflow-deepseek-ocr": {
        "category": "OCR",
        "name": "硅基流动 DeepSeek-OCR",
        "base_url": "https://api.siliconflow.cn/v1",
        "model_id": "deepseek-ai/DeepSeek-OCR",
        "max_dimension": None,
    },
}
