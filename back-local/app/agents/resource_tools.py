"""AgentScope tools for searching and reading indexed resources."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any, ClassVar

from agentscope.message import TextBlock, ToolResultState
from agentscope.permission import PermissionBehavior, PermissionContext, PermissionDecision
from agentscope.tool import ToolBase, ToolChunk

from app.application.resource_tool_service import ResourceToolService


class ResourceToolBase(ToolBase):
    is_concurrency_safe = True
    is_read_only = True
    is_external_tool = False
    is_state_injected = False
    is_mcp = False

    def __init__(self, resources: ResourceToolService) -> None:
        super().__init__()
        self._resources = resources

    async def check_permissions(
        self,
        tool_input: dict[str, Any],
        context: PermissionContext,
    ) -> PermissionDecision:
        return PermissionDecision(
            behavior=PermissionBehavior.ALLOW,
            message="本地资源工具只读取已建立的资源索引和显式导入文件。",
        )

    async def _result(self, operation: Callable[[], dict[str, Any]]) -> ToolChunk:
        try:
            payload = await asyncio.to_thread(operation)
        except (LookupError, RuntimeError, ValueError, OSError) as error:
            return ToolChunk(
                content=[TextBlock(text=str(error))],
                state=ToolResultState.ERROR,
                metadata={"error": error.__class__.__name__},
            )
        return ToolChunk(
            content=[TextBlock(text=json.dumps(payload, ensure_ascii=False, default=str))],
            state=ToolResultState.SUCCESS,
            metadata=self._metadata(payload),
        )

    @staticmethod
    def _metadata(payload: dict[str, Any]) -> dict[str, Any]:
        resource = payload.get("resource")
        return {
            "resourceId": resource.get("id") if isinstance(resource, dict) else payload.get("id"),
            "total": payload.get("total"),
            "source": payload.get("source"),
            "searchMode": payload.get("mode"),
            "modelId": payload.get("modelId"),
        }


class SearchLocalResourcesTool(ResourceToolBase):
    name = "search_local_resources"
    description = (
        "Search the local resource index by title, summary, source, URL, or stored text. "
        "Use this before reading a resource when the user refers to saved documents, "
        "images, videos, articles, posts, or previously collected material."
    )
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": 500},
            "resource_type": {
                "type": "string",
                "enum": ["DOCUMENT", "IMAGE", "VIDEO", "ARTICLE", "POST"],
            },
            "limit": {"type": "integer", "default": 8, "minimum": 1, "maximum": 20},
        },
        "required": ["query"],
    }

    async def call(
        self,
        query: str,
        resource_type: str | None = None,
        limit: int = 8,
    ) -> ToolChunk:
        return await self._result(lambda: self._resources.search(query, resource_type, limit))


class GetResourceMetadataTool(ResourceToolBase):
    name = "get_resource_metadata"
    description = "Read complete metadata for one indexed resource without opening or downloading it."
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {"resource_id": {"type": "string", "minLength": 1, "maxLength": 64}},
        "required": ["resource_id"],
    }

    async def call(self, resource_id: str) -> ToolChunk:
        return await self._result(lambda: self._resources.metadata(resource_id))


class ReadResourceTool(ResourceToolBase):
    name = "read_resource"
    description = (
        "Read text from a local text document or from text already stored in a remote "
        "resource index. It never fetches remote article bodies. Use OCR instead for images or PDFs."
    )
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "resource_id": {"type": "string", "minLength": 1, "maxLength": 64},
            "max_chars": {"type": "integer", "default": 20000, "minimum": 1000, "maximum": 50000},
        },
        "required": ["resource_id"],
    }

    async def call(self, resource_id: str, max_chars: int = 20000) -> ToolChunk:
        return await self._result(lambda: self._resources.read(resource_id, max_chars))


class RecognizeResourceTextTool(ResourceToolBase):
    name = "recognize_resource_text"
    description = (
        "Recognize text in an indexed local image/PDF or a remote image reference. "
        "Uses PaddleOCR-VL 1.5 first and automatically falls back to DeepSeek-OCR."
    )
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "resource_id": {"type": "string", "minLength": 1, "maxLength": 64},
            "mode": {"type": "string", "enum": ["TEXT", "MARKDOWN"], "default": "TEXT"},
        },
        "required": ["resource_id"],
    }
    is_concurrency_safe = False
    is_external_tool = True

    async def call(self, resource_id: str, mode: str = "TEXT") -> ToolChunk:
        return await self._result(lambda: self._resources.recognize(resource_id, mode))
