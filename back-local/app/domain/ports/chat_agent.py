"""Agent runtime port used by the chat application service."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from app.domain.entities.chat import ChatAgentEvent, ChatMessage, ChatModelRuntimeInfo


class ChatAgentPort(Protocol):
    def get_model_info(self, model_configuration_id: str) -> ChatModelRuntimeInfo: ...

    def stream_reply(
        self,
        model_configuration_id: str,
        messages: list[ChatMessage],
        web_search_enabled: bool = False,
        skill_ids: list[str] | None = None,
    ) -> AsyncIterator[ChatAgentEvent]: ...
