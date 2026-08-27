"""Persistence port for general chat."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol

from app.domain.entities.chat import ChatContentPart, ChatConversation, ChatMessage, ChatRun


class ChatRepositoryPort(Protocol):
    def list_conversations(self) -> list[ChatConversation]: ...

    def get_conversation(self, conversation_id: str) -> ChatConversation | None: ...

    def create_conversation(
        self, title: str, model_configuration_id: str | None = None
    ) -> ChatConversation: ...

    def update_conversation(
        self, conversation_id: str, values: dict[str, Any]
    ) -> ChatConversation | None: ...

    def delete_conversation(self, conversation_id: str) -> bool: ...

    def list_messages(self, conversation_id: str) -> list[ChatMessage]: ...

    def append_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        *,
        parts: list[ChatContentPart] | None = None,
        status: str = "COMPLETED",
        token_count: int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ChatMessage: ...

    def create_run(
        self,
        conversation_id: str,
        model_configuration_id: str,
        user_message_id: str,
        web_search_enabled: bool,
        skill_ids: list[str] | None = None,
    ) -> ChatRun: ...

    def get_run(self, run_id: str) -> ChatRun | None: ...

    def update_run(self, run_id: str, values: dict[str, Any]) -> ChatRun | None: ...

    def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        assistant_message_id: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        finished_at: datetime | None = None,
    ) -> ChatRun | None: ...

    def start_tool_invocation(
        self,
        run_id: str,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> None: ...

    def finish_tool_invocation(
        self,
        run_id: str,
        tool_call_id: str,
        status: str,
        result_summary: str | None = None,
        error_message: str | None = None,
    ) -> None: ...
