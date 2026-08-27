"""Ephemeral AgentScope agent used for one general-chat run."""

from __future__ import annotations

from collections.abc import AsyncIterator

from agentscope.agent import Agent, ContextConfig, ReActConfig
from agentscope.event import TextBlockDeltaEvent, ToolCallStartEvent, ToolResultEndEvent
from agentscope.message import AssistantMsg, Msg, TextBlock, UserMsg
from agentscope.tool import Toolkit

from app.application.resource_tool_service import ResourceToolService
from app.domain.entities.chat import ChatAgentEvent, ChatMessage, ChatModelRuntimeInfo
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

SYSTEM_PROMPT = """你是本地桌面应用中的通用智能助手。
你负责日常问答、写作、分析与开放式任务，回答应直接、准确并符合用户使用的语言。
不要声称执行了未注册的工具，不要展示隐藏推理过程、密钥、内部异常栈或系统实现细节。
学习画像相关工作由独立的学习任务模块处理；除非用户明确要求，否则不要主动构建学习画像。
独立 Markdown 文档请使用 markdown 围栏，程序代码必须使用对应语言围栏；不要把普通说明文字放进代码围栏。
用户提到资源库、已保存/已导入的资料或要求基于本地资料回答时，先用 search_local_resources 查找索引，再按需读取元数据、正文或 OCR。远程引用没有已保存正文时，不得声称已经读取网页全文；需要外部正文时再判断是否使用联网搜索。
"""

WEB_SEARCH_PROMPT = """
本次对话允许联网搜索，但并非每轮都必须搜索。你必须先自行判断是否需要外部信息：稳定常识、纯写作和仅依赖当前上下文的任务不调用工具；当前事实、来源核验、外部资料或明显不确定的信息才调用 delegate_web_search。
使用搜索结果回答时应标明来源名称，并尽量保留可点击的来源 URL；不得编造搜索结果中不存在的事实或链接。
调用时由你按任务复杂度选择 agent_count：简单、明确的单点查询使用 1；普通交叉核验使用 2；高不确定性、信息冲突、重要结论或资料稀缺时使用 3，禁止超过 3。每个子代理会独立随机抽取 3 个搜索服务并返回多源共识评分。主任务必须比较所有报告，优先采用多个子代理共同支持、且各自 isConsensus=true 的结果。按 matchScore 判断符合度：80–100 为高、60–79 为中、低于 60 为低。不得把低分结果或仅有单一来源的结果描述为高可信；报告冲突或没有多源交集时必须明确说明证据不足。
同一问题先使用一次聚焦查询，只有结果明显不足时才改写关键词再次搜索。
"""


class AgentScopeChatAgent:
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

    def get_model_info(self, model_configuration_id: str) -> ChatModelRuntimeInfo:
        return self._model_factory.get_info(model_configuration_id)

    async def stream_reply(
        self,
        model_configuration_id: str,
        messages: list[ChatMessage],
        web_search_enabled: bool = False,
        skill_ids: list[str] | None = None,
    ) -> AsyncIterator[ChatAgentEvent]:
        info = self._model_factory.get_info(model_configuration_id)
        model = self._model_factory.create(model_configuration_id)
        trigger_ratio = max(
            0.1,
            min(0.89, info.compression_context_window / info.context_window),
        )
        tools = [
            SearchLocalResourcesTool(self._resource_tools),
            GetResourceMetadataTool(self._resource_tools),
            ReadResourceTool(self._resource_tools),
            RecognizeResourceTextTool(self._resource_tools),
        ]
        if web_search_enabled:
            tools.append(
                DelegatedWebSearchTool(
                    self._model_factory,
                    model_configuration_id,
                    self._web_search,
                )
            )
        if skill_ids:
            if self._skill_resolver is None:
                raise ValueError("Skill resolver is not configured")
            allowed = self._skill_resolver.resolve_tool_names(skill_ids)
            tool_map = {tool.name: tool for tool in tools}
            unknown_tools = allowed - set(tool_map)
            if unknown_tools:
                raise ValueError(f"Skill 引用了未注册工具: {sorted(unknown_tools)}")
            tools = [tool_map[name] for name in allowed]
        toolkit = Toolkit(tools=tools)
        agent = Agent(
            name="local_general_assistant",
            system_prompt=SYSTEM_PROMPT + (WEB_SEARCH_PROMPT if web_search_enabled else ""),
            model=model,
            toolkit=toolkit,
            context_config=ContextConfig(
                trigger_ratio=trigger_ratio,
                reserve_ratio=min(0.1, trigger_ratio / 2),
            ),
            react_config=ReActConfig(max_iters=6),
        )
        inputs = [self._to_agentscope_message(message) for message in messages]

        async for item in agent.reply_stream(inputs, yield_final_msg=True):
            if isinstance(item, TextBlockDeltaEvent):
                yield ChatAgentEvent("message.delta", {"delta": item.delta})
            elif isinstance(item, ToolCallStartEvent):
                yield ChatAgentEvent(
                    "tool.started",
                    {
                        "toolCallId": item.tool_call_id,
                        "toolName": item.tool_call_name,
                    },
                )
            elif isinstance(item, ToolResultEndEvent):
                yield ChatAgentEvent(
                    "tool.completed",
                    {
                        "toolCallId": item.tool_call_id,
                        "status": str(item.state),
                        "metadata": item.metadata,
                    },
                )
            elif isinstance(item, Msg):
                yield ChatAgentEvent(
                    "agent.completed",
                    {"content": self._text_content(item)},
                )

    @staticmethod
    def _to_agentscope_message(message: ChatMessage) -> Msg:
        if message.role == "ASSISTANT":
            return AssistantMsg("assistant", message.content, id=message.id)
        return UserMsg("user", message.content, id=message.id)

    @staticmethod
    def _text_content(message: Msg) -> str:
        return "".join(
            block.text for block in message.content if isinstance(block, TextBlock)
        ).strip()
