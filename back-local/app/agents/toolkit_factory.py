"""Build the controlled AgentScope Toolkit for one chat run."""

from __future__ import annotations

from collections.abc import Iterable

from agentscope.tool import ToolBase, Toolkit

from app.application.resource_tool_service import ResourceToolService
from app.domain.ports import WebSearchPort
from app.infrastructure.providers.model_runtime_factory import ModelRuntimeFactory

from .delegated_web_search_tool import DelegatedWebSearchTool
from .resource_tools import (
    GetResourceMetadataTool,
    ReadResourceTool,
    RecognizeResourceTextTool,
    SearchLocalResourcesTool,
)
from .skill_resolver import SkillResolver
from .web_search_tool import WebSearchTool


class ToolkitFactory:
    """Compose tools after applying the SkillResolver allow-list.

    Tool implementations remain application-backed. This factory only decides
    which already-registered tools are visible to an AgentScope Agent.
    """

    def __init__(
        self,
        model_factory: ModelRuntimeFactory,
        web_search: WebSearchPort,
        resource_tools: ResourceToolService,
        skill_resolver: SkillResolver | None = None,
    ) -> None:
        self._model_factory = model_factory
        self._web_search = web_search
        self._resource_tools = resource_tools
        self._skill_resolver = skill_resolver

    def create(
        self,
        model_configuration_id: str,
        web_search_enabled: bool = False,
        skill_ids: Iterable[str] | None = None,
    ) -> Toolkit:
        """Create a Toolkit for one run without exposing unrequested tools."""
        tools_by_name = self._registered_tools(
            model_configuration_id, web_search_enabled
        )
        selected_skill_ids = list(skill_ids or [])
        if selected_skill_ids:
            if self._skill_resolver is None:
                raise ValueError("Skill resolver is not configured")
            allowed = self._skill_resolver.resolve_tool_names(selected_skill_ids)
            unknown_tools = allowed - set(tools_by_name)
            if unknown_tools:
                raise ValueError(f"Skill 引用了未注册工具: {sorted(unknown_tools)}")
            tools = [tools_by_name[name] for name in sorted(allowed)]
        else:
            default_names = [
                "search_local_resources",
                "get_resource_metadata",
                "read_resource",
                "recognize_resource_text",
            ]
            if web_search_enabled:
                default_names.append("delegate_web_search")
            tools = [tools_by_name[name] for name in default_names]
        return Toolkit(tools=tools)

    def _registered_tools(
        self, model_configuration_id: str, web_search_enabled: bool
    ) -> dict[str, ToolBase]:
        tools: list[ToolBase] = [
            SearchLocalResourcesTool(self._resource_tools),
            GetResourceMetadataTool(self._resource_tools),
            ReadResourceTool(self._resource_tools),
            RecognizeResourceTextTool(self._resource_tools),
        ]
        if web_search_enabled:
            tools.extend(
                [
                    DelegatedWebSearchTool(
                        self._model_factory,
                        model_configuration_id,
                        self._web_search,
                    ),
                    WebSearchTool(self._web_search),
                ]
            )
        return {tool.name: tool for tool in tools}
