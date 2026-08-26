"""Delegate one search task to one-to-three independent AgentScope workers."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, ClassVar

from agentscope.agent import Agent, ReActConfig
from agentscope.message import Msg, TextBlock, ToolResultState, UserMsg
from agentscope.permission import PermissionBehavior, PermissionContext, PermissionDecision
from agentscope.tool import ToolBase, ToolChunk, Toolkit

from app.domain.ports import WebSearchPort
from app.infrastructure.providers.model_runtime_factory import ModelRuntimeFactory

from .web_search_tool import WebSearchTool

SEARCH_WORKER_PROMPT = """你是联网搜索子代理，只负责为主代理搜集和核验外部证据。
收到任务后必须且只能调用一次 web_search。该工具会随机选择 3 个搜索 API，并完成 URL/标题交集、相关度和符合度计算。
工具返回后，用简洁中文总结：抽取了哪些服务、多源交集结果、符合度、关键事实和真实来源 URL。
只使用工具返回的事实；不得补造链接、发布日期或版本信息。低于 60 分或单一来源的信息必须标明证据偏弱。
"""


class DelegatedWebSearchTool(ToolBase):
    name = "delegate_web_search"
    description = (
        "Delegate a web research task to one, two, or three independent search "
        "sub-agents. Decide agent_count from task complexity: 1 for a focused "
        "lookup, 2 for normal cross-checking, and 3 only for uncertain, conflicting, "
        "or high-importance research. "
        "Each sub-agent randomly selects three configured search APIs, computes "
        "cross-provider intersections and relevance scores, then returns its "
        "evidence report. Compare all returned reports before answering."
    )
    input_schema: ClassVar[dict[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A focused research query for all delegated sub-agents.",
                "minLength": 1,
                "maxLength": 500,
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum fused results returned by each sub-agent.",
                "default": 6,
                "minimum": 1,
                "maximum": 8,
            },
            "agent_count": {
                "type": "integer",
                "description": (
                    "Number of search sub-agents to delegate: 1 for a simple lookup, "
                    "2 for normal verification, or 3 for difficult/high-uncertainty tasks."
                ),
                "minimum": 1,
                "maximum": 3,
            },
        },
        "required": ["query", "agent_count"],
    }
    is_concurrency_safe = False
    is_read_only = True
    is_external_tool = False
    is_state_injected = False
    is_mcp = False
    _delegation_slots = asyncio.Semaphore(2)

    def __init__(
        self,
        model_factory: ModelRuntimeFactory,
        model_configuration_id: str,
        search: WebSearchPort,
    ) -> None:
        super().__init__()
        self._model_factory = model_factory
        self._model_configuration_id = model_configuration_id
        self._search = search

    async def check_permissions(
        self,
        tool_input: dict[str, Any],
        context: PermissionContext,
    ) -> PermissionDecision:
        return PermissionDecision(
            behavior=PermissionBehavior.ALLOW,
            message="Delegated search sub-agents are read-only and explicitly enabled.",
        )

    async def call(
        self,
        query: str,
        agent_count: int,
        max_results: int = 6,
    ) -> ToolChunk:
        keyword = query.strip()
        worker_count = max(1, min(int(agent_count), 3))
        if not keyword:
            return ToolChunk(
                content=[TextBlock(text="搜索任务不能为空")],
                state=ToolResultState.ERROR,
                metadata={"query": query, "subAgentCount": worker_count},
            )

        started = time.perf_counter()
        worker_names = [
            f"search_researcher_{index}"
            for index in range(1, worker_count + 1)
        ]
        try:
            async with self._delegation_slots:
                worker_results = await asyncio.wait_for(
                    asyncio.gather(
                        *(
                            self._run_worker(name, keyword, max_results)
                            for name in worker_names
                        ),
                        return_exceptions=True,
                    ),
                    timeout=180,
                )
        except TimeoutError:
            worker_results = [
                TimeoutError("search delegation timed out")
                for _ in worker_names
            ]
        reports: list[dict[str, Any]] = []
        for index, result in enumerate(worker_results, start=1):
            if isinstance(result, BaseException):
                reports.append({
                    "name": f"search_researcher_{index}",
                    "status": "ERROR",
                    "error": f"子代理执行失败: {result.__class__.__name__}",
                })
            else:
                reports.append(result)

        successful = [item for item in reports if item.get("search")]
        duration_ms = round((time.perf_counter() - started) * 1000)
        metadata = self._metadata(
            keyword,
            worker_count,
            reports,
            successful,
            duration_ms,
        )
        payload = {
            "query": keyword,
            "strategy": "model-selected-search-sub-agents",
            "delegatedAgentCount": worker_count,
            "instructions": (
                "综合所有成功子代理的报告。多名子代理时优先采用报告间共同支持、"
                "且各自多源共识和符合度更高的事实；只有一名时必须严格按其证据等级表述。"
                "若报告冲突、单一来源或评分偏低，必须明确说明不确定性。"
            ),
            "subAgents": reports,
        }
        if not successful:
            return ToolChunk(
                content=[TextBlock(text=json.dumps(payload, ensure_ascii=False))],
                state=ToolResultState.ERROR,
                metadata=metadata,
            )
        return ToolChunk(
            content=[TextBlock(text=json.dumps(payload, ensure_ascii=False))],
            state=ToolResultState.SUCCESS,
            metadata=metadata,
        )

    async def _run_worker(
        self,
        name: str,
        query: str,
        max_results: int,
    ) -> dict[str, Any]:
        search_tool = WebSearchTool(self._search)
        worker = Agent(
            name=name,
            system_prompt=SEARCH_WORKER_PROMPT,
            model=self._model_factory.create(self._model_configuration_id),
            toolkit=Toolkit(tools=[search_tool]),
            react_config=ReActConfig(max_iters=3),
        )
        prompt = (
            f"搜索并核验以下任务：{query}\n"
            f"调用 web_search 时将 max_results 设为 {max(1, min(max_results, 8))}。"
        )
        final_message = await worker.reply(UserMsg("search_coordinator", prompt))
        report = self._text_content(final_message)
        if search_tool.last_result is None:
            return {
                "name": name,
                "status": "ERROR",
                "report": report,
                "error": search_tool.last_error or "子代理未执行搜索工具",
            }
        return {
            "name": name,
            "status": "SUCCESS",
            "report": report,
            "search": search_tool.last_result,
        }

    @staticmethod
    def _metadata(
        query: str,
        worker_count: int,
        reports: list[dict[str, Any]],
        successful: list[dict[str, Any]],
        duration_ms: int,
    ) -> dict[str, Any]:
        workers: list[dict[str, Any]] = []
        providers: list[str] = []
        intersections = 0
        scores: list[int] = []
        for report in reports:
            search = report.get("search")
            worker = {
                "name": report["name"],
                "status": report.get("status", "ERROR"),
            }
            if isinstance(search, dict):
                selected = list(search.get("providers", []))
                providers.extend(selected)
                intersection = int(search.get("intersectionTotal", 0))
                score = int(search.get("averageMatchScore", 0))
                intersections += intersection
                scores.append(score)
                worker.update({
                    "providers": selected,
                    "intersectionTotal": intersection,
                    "averageMatchScore": score,
                    "total": int(search.get("total", 0)),
                })
            elif report.get("error"):
                worker["error"] = str(report["error"])[:180]
            workers.append(worker)
        return {
            "query": query,
            "provider": "SUB_AGENTS",
            "subAgentCount": worker_count,
            "successfulSubAgents": len(successful),
            "apiCallCount": sum(len(item.get("providers", [])) for item in workers),
            "providers": list(dict.fromkeys(providers)),
            "intersectionTotal": intersections,
            "averageMatchScore": round(sum(scores) / len(scores)) if scores else 0,
            "durationMs": duration_ms,
            "workers": workers,
            "resources": DelegatedWebSearchTool._resource_results(successful),
        }

    @staticmethod
    def _resource_results(successful: list[dict[str, Any]]) -> list[dict[str, Any]]:
        resources: list[dict[str, Any]] = []
        seen: set[str] = set()
        for report in successful:
            search = report.get("search")
            if not isinstance(search, dict):
                continue
            for item in search.get("results", []):
                if not isinstance(item, dict):
                    continue
                source = str(item.get("sourceUrl") or item.get("url") or "").strip()
                if not source or source in seen:
                    continue
                seen.add(source)
                resources.append({
                    "type": "search_result",
                    "resultKind": item.get("resultKind") or "article",
                    "title": item.get("title") or "未命名结果",
                    "url": item.get("url"),
                    "sourceUrl": item.get("sourceUrl"),
                    "thumbnailUrl": item.get("thumbnailUrl"),
                    "sourceName": item.get("sourceName"),
                    "snippet": item.get("snippet"),
                    "publishedAt": item.get("publishedAt"),
                    "metadata": {
                        "providers": item.get("providers") or [],
                        "isConsensus": bool(item.get("isConsensus")),
                        "matchScore": item.get("matchScore"),
                        "matchLevel": item.get("matchLevel"),
                    },
                })
                if len(resources) >= 12:
                    return resources
        return resources

    @staticmethod
    def _text_content(message: Msg) -> str:
        return "".join(
            block.text for block in message.content if isinstance(block, TextBlock)
        ).strip()
