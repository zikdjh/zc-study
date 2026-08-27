"""SQLAlchemy implementation of the general chat repository port."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities.chat import ChatContentPart, ChatConversation, ChatMessage, ChatRun
from app.infrastructure.persistence.models.chat import (
    ChatConversationModel,
    ChatMessageModel,
    ChatRunModel,
    ChatToolInvocationModel,
)


def utcnow() -> datetime:
    return datetime.now(UTC)


class ChatRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_conversations(self) -> list[ChatConversation]:
        with self._session_factory() as session:
            models = session.scalars(
                select(ChatConversationModel)
                .where(ChatConversationModel.status == "ACTIVE")
                .order_by(ChatConversationModel.updated_at.desc())
            ).all()
            return [self._conversation(model) for model in models]

    def get_conversation(self, conversation_id: str) -> ChatConversation | None:
        with self._session_factory() as session:
            model = session.get(ChatConversationModel, conversation_id)
            return self._conversation(model) if model else None

    def create_conversation(
        self, title: str, model_configuration_id: str | None = None
    ) -> ChatConversation:
        with self._session_factory.begin() as session:
            model = ChatConversationModel(
                title=title,
                summary="等待输入问题",
                model_configuration_id=model_configuration_id,
            )
            session.add(model)
            session.flush()
            return self._conversation(model)

    def update_conversation(
        self, conversation_id: str, values: dict[str, Any]
    ) -> ChatConversation | None:
        with self._session_factory.begin() as session:
            model = session.get(ChatConversationModel, conversation_id)
            if model is None:
                return None
            for key, value in values.items():
                setattr(model, key, value)
            model.updated_at = utcnow()
            session.flush()
            return self._conversation(model)

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._session_factory.begin() as session:
            model = session.get(ChatConversationModel, conversation_id)
            if model is None:
                return False
            session.delete(model)
            return True

    def list_messages(self, conversation_id: str) -> list[ChatMessage]:
        with self._session_factory() as session:
            models = session.scalars(
                select(ChatMessageModel)
                .where(ChatMessageModel.conversation_id == conversation_id)
                .order_by(ChatMessageModel.sequence)
            ).all()
            return [self._message(model) for model in models]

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
    ) -> ChatMessage:
        with self._session_factory.begin() as session:
            conversation = session.get(ChatConversationModel, conversation_id)
            if conversation is None:
                raise ValueError("conversation not found")
            max_sequence = session.scalar(
                select(func.max(ChatMessageModel.sequence)).where(
                    ChatMessageModel.conversation_id == conversation_id
                )
            )
            message = ChatMessageModel(
                conversation_id=conversation_id,
                sequence=int(max_sequence or 0) + 1,
                role=role,
                content=content,
                status=status,
                token_count=token_count,
                content_parts=[part.to_dict() for part in (parts or [])],
                message_metadata=metadata or {},
            )
            session.add(message)
            conversation.message_count += 1
            conversation.last_message_at = utcnow()
            conversation.updated_at = conversation.last_message_at
            conversation.summary = content[:160]
            if role == "USER" and conversation.message_count == 1:
                conversation.title = content[:18] or "新会话"
            session.flush()
            return self._message(message)

    def create_run(
        self,
        conversation_id: str,
        model_configuration_id: str,
        user_message_id: str,
        web_search_enabled: bool,
        skill_ids: list[str] | None = None,
    ) -> ChatRun:
        with self._session_factory.begin() as session:
            conversation = session.get(ChatConversationModel, conversation_id)
            if conversation is None:
                raise ValueError("conversation not found")
            conversation.model_configuration_id = model_configuration_id
            conversation.updated_at = utcnow()
            model = ChatRunModel(
                conversation_id=conversation_id,
                model_configuration_id=model_configuration_id,
                user_message_id=user_message_id,
                web_search_enabled=web_search_enabled,
                skill_ids=skill_ids or [],
            )
            session.add(model)
            session.flush()
            return self._run(model)

    def get_run(self, run_id: str) -> ChatRun | None:
        with self._session_factory() as session:
            model = session.get(ChatRunModel, run_id)
            return self._run(model) if model else None

    def update_run(self, run_id: str, values: dict[str, Any]) -> ChatRun | None:
        with self._session_factory.begin() as session:
            model = session.get(ChatRunModel, run_id)
            if model is None:
                return None
            for key, value in values.items():
                setattr(model, key, value)
            model.updated_at = utcnow()
            session.flush()
            return self._run(model)

    def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        assistant_message_id: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        finished_at: datetime | None = None,
    ) -> ChatRun | None:
        values: dict[str, Any] = {
            "status": status,
            "finished_at": finished_at or utcnow(),
            "error_code": error_code,
            "error_message": error_message,
        }
        if assistant_message_id is not None:
            values["assistant_message_id"] = assistant_message_id
        return self.update_run(run_id, values)

    def start_tool_invocation(
        self,
        run_id: str,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> None:
        with self._session_factory.begin() as session:
            model = session.scalar(
                select(ChatToolInvocationModel).where(
                    ChatToolInvocationModel.run_id == run_id,
                    ChatToolInvocationModel.tool_call_id == tool_call_id,
                )
            )
            if model is None:
                session.add(ChatToolInvocationModel(
                    run_id=run_id,
                    tool_call_id=tool_call_id,
                    tool_name=tool_name,
                    arguments=arguments or {},
                ))
            else:
                model.tool_name = tool_name
                model.status = "RUNNING"
                model.arguments = arguments or model.arguments
                model.error_message = None
                model.finished_at = None

    def finish_tool_invocation(
        self,
        run_id: str,
        tool_call_id: str,
        status: str,
        result_summary: str | None = None,
        error_message: str | None = None,
    ) -> None:
        with self._session_factory.begin() as session:
            model = session.scalar(
                select(ChatToolInvocationModel).where(
                    ChatToolInvocationModel.run_id == run_id,
                    ChatToolInvocationModel.tool_call_id == tool_call_id,
                )
            )
            if model is None:
                return
            model.status = status.upper()[:24]
            model.result_summary = result_summary
            model.error_message = error_message
            model.finished_at = utcnow()

    @staticmethod
    def _conversation(model: ChatConversationModel) -> ChatConversation:
        return ChatConversation(
            id=model.id,
            title=model.title,
            summary=model.summary,
            status=model.status,
            model_configuration_id=model.model_configuration_id,
            message_count=model.message_count,
            last_message_at=model.last_message_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _message(model: ChatMessageModel) -> ChatMessage:
        return ChatMessage(
            id=model.id,
            conversation_id=model.conversation_id,
            sequence=model.sequence,
            role=model.role,  # type: ignore[arg-type]
            content=model.content,
            parts=tuple(
                ChatContentPart.from_dict(item)
                for item in (model.content_parts or [])
                if isinstance(item, dict)
            ),
            status=model.status,
            token_count=model.token_count,
            metadata=model.message_metadata or {},
            created_at=model.created_at,
        )

    @staticmethod
    def _run(model: ChatRunModel) -> ChatRun:
        return ChatRun(
            id=model.id,
            conversation_id=model.conversation_id,
            model_configuration_id=model.model_configuration_id,
            user_message_id=model.user_message_id,
            assistant_message_id=model.assistant_message_id,
            status=model.status,
            web_search_enabled=model.web_search_enabled,
            skill_ids=tuple(model.skill_ids or []),
            prompt_tokens=model.prompt_tokens,
            completion_tokens=model.completion_tokens,
            error_code=model.error_code,
            error_message=model.error_message,
            started_at=model.started_at,
            finished_at=model.finished_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
