"""AgentScope read-only tool backed by the application web-search port."""

from __future__ import annotations

import asyncio
import json
from typing import Any, ClassVar

from agentscope.message import TextBlock, ToolResultState
from agentscope.permission import PermissionBehavior, PermissionContext, PermissionDecision
from agentscope.tool import ToolBase, ToolChunk

from app.domain.ports import WebSearchPort


class WebSearchTool(ToolBase):
    name = "web_search"
    description = (
        "Search the public web with three randomly selected providers and rank "
        "cross-provider consensus for current or externally verifiable information. "
        "Use it when the user asks for recent facts, sources, articles, images, "
        "videos, product information, or anything that may have changed. "
        "Prefer results with isConsensus=true and higher matchScore. Ground answers "
        "in the supplied titles, snippets and source URLs."
    )
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A focused web-search query.",
                "minLength": 1,
                "maxLength": 500,
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return.",
                "default": 8,
                "minimum": 1,
                "maximum": 10,
            },
        },
        "required": ["query"],
    }
    is_concurrency_safe = False
    is_read_only = True
    is_external_tool = False
    is_state_injected = False
    is_mcp = False

    def __init__(self, search: WebSearchPort) -> None:
        super().__init__()
        self._search = search
        self.last_result: dict[str, Any] | None = None
        self.last_error: str | None = None
        self._called = False

    async def check_permissions(
        self,
        tool_input: dict[str, Any],
        context: PermissionContext,
    ) -> PermissionDecision:
        return PermissionDecision(
            behavior=PermissionBehavior.ALLOW,
            message="Web search is read-only and was enabled for this chat run.",
        )

    async def call(self, query: str, max_results: int = 8) -> ToolChunk:
        if self._called:
            return ToolChunk(
                content=[TextBlock(text="该搜索子代理已经完成本次唯一搜索任务")],
                state=ToolResultState.ERROR,
                metadata={"query": query, "total": 0, "duplicateCall": True},
            )
        self._called = True
        try:
            result = await asyncio.to_thread(self._search.search, query, max_results)
        except ValueError as error:
            self.last_error = str(error)
            return ToolChunk(
                content=[TextBlock(text=f"网络搜索失败：{error}")],
                state=ToolResultState.ERROR,
                metadata={"query": query, "total": 0},
            )
        self.last_result = result
        self.last_error = None
        return ToolChunk(
            content=[TextBlock(text=json.dumps(result, ensure_ascii=False))],
            state=ToolResultState.SUCCESS,
            metadata={
                "query": result["query"],
                "provider": result["provider"],
                "providers": result["providers"],
                "successfulProviders": result["successfulProviders"],
                "total": result["total"],
                "intersectionTotal": result["intersectionTotal"],
                "averageMatchScore": result["averageMatchScore"],
                "durationMs": result.get("durationMs"),
            },
        )
