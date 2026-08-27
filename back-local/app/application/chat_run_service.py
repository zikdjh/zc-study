"""Application orchestration for persisted, streaming general chat runs."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from app.application.chat_content import flatten_parts, normalize_parts, split_assistant_content
from app.application.chat_events import ChatEventBroker, ChatStreamEvent
from app.application.permission_policy import PermissionPolicy
from app.application.plugin_service import PluginService
from app.domain.entities.chat import ChatContentPart, ChatConversation, ChatMessage, ChatRun
from app.domain.ports import ChatAgentPort, ChatRepositoryPort


def utcnow() -> datetime:
    return datetime.now(UTC)


def estimate_tokens(text: str) -> int:
    cjk = sum(1 for character in text if "\u3400" <= character <= "\u9fff")
    return cjk + max(0, len(text) - cjk + 3) // 4


class ChatRunService:
    def __init__(
        self,
        repository: ChatRepositoryPort,
        agent: ChatAgentPort,
        event_broker: ChatEventBroker,
        permission_policy: PermissionPolicy | None = None,
        plugin_service: PluginService | None = None,
    ) -> None:
        self.repository = repository
        self.agent = agent
        self.event_broker = event_broker
        self.permission_policy = permission_policy
        self.plugin_service = plugin_service
        self._tasks: dict[str, asyncio.Task[None]] = {}

    def list_conversations(self) -> list[dict[str, Any]]:
        return [self.conversation_dict(item) for item in self.repository.list_conversations()]

    def create_conversation(
        self, title: str = "新会话", model_configuration_id: str | None = None
    ) -> dict[str, Any]:
        if model_configuration_id:
            self.agent.get_model_info(model_configuration_id)
        return self.conversation_dict(
            self.repository.create_conversation(title.strip() or "新会话", model_configuration_id)
        )

    def update_conversation(
        self, conversation_id: str, values: dict[str, Any]
    ) -> dict[str, Any] | None:
        if values.get("model_configuration_id"):
            self.agent.get_model_info(values["model_configuration_id"])
        conversation = self.repository.update_conversation(conversation_id, values)
        return self.conversation_dict(conversation) if conversation else None

    async def delete_conversation(self, conversation_id: str) -> bool:
        for run_id, task in list(self._tasks.items()):
            run = self.repository.get_run(run_id)
            if run and run.conversation_id == conversation_id:
                task.cancel()
        return self.repository.delete_conversation(conversation_id)

    def list_messages(self, conversation_id: str) -> list[dict[str, Any]] | None:
        if self.repository.get_conversation(conversation_id) is None:
            return None
        return [self.message_dict(item) for item in self.repository.list_messages(conversation_id)]

    def start_run(
        self,
        conversation_id: str,
        model_configuration_id: str,
        content: str,
        web_search_enabled: bool,
        parts: list[ChatContentPart] | None = None,
        skill_ids: list[str] | None = None,
        skill_confirmation_accepted: bool = False,
    ) -> dict[str, Any]:
        conversation = self.repository.get_conversation(conversation_id)
        if conversation is None:
            raise LookupError("conversation not found")
        selected_skill_ids = skill_ids or []
        skill_evaluations: list[dict[str, Any]] = []
        if selected_skill_ids:
            if self.permission_policy is None or self.plugin_service is None:
                raise ValueError("Skill permission policy is not configured")
            skill_evaluations = self.permission_policy.evaluate(selected_skill_ids)
        confirmation_required = bool(
            skill_evaluations
            and any(item["confirmationRequired"] for item in skill_evaluations)
            and not skill_confirmation_accepted
        )
        model_info = self.agent.get_model_info(model_configuration_id)
        user_parts = normalize_parts(parts, content.strip())
        message_content = flatten_parts(user_parts).strip()
        if not message_content:
            raise ValueError("message content is required")
        user_message = self.repository.append_message(
            conversation_id,
            "USER",
            message_content,
            parts=list(user_parts),
            token_count=estimate_tokens(message_content),
        )
        run = self.repository.create_run(
            conversation_id,
            model_configuration_id,
            user_message.id,
            web_search_enabled,
            selected_skill_ids,
        )
        skill_runs = (
            self.plugin_service.create_skill_runs(skill_evaluations, run.id)
            if skill_evaluations and self.plugin_service is not None
            else []
        )
        if confirmation_required:
            self.repository.update_run(
                run.id,
                {
                    "status": "WAITING_CONFIRMATION",
                    "error_code": "SKILL_CONFIRMATION_REQUIRED",
                    "error_message": "所选 Skill 需要用户确认后才能执行",
                },
            )
            if self.plugin_service is not None:
                self.plugin_service.set_skill_runs_status(
                    [str(item["id"]) for item in skill_runs], "WAITING_CONFIRMATION"
                )
            asyncio.create_task(
                self._publish_confirmation_required(run.id, skill_runs),
                name=f"chat-confirmation-{run.id}",
            )
        else:
            self._schedule_run(run.id, selected_skill_ids, skill_runs)
        persisted_run = self.repository.get_run(run.id) or run
        return {
            "run": self.run_dict(persisted_run),
            "userMessage": self.message_dict(user_message),
            "model": {
                "id": model_info.id,
                "name": model_info.name,
                "contextWindow": model_info.context_window,
                "compressionContextWindow": model_info.compression_context_window,
            },
            "skillRuns": skill_runs,
            "confirmationRequired": confirmation_required,
        }

    def _schedule_run(
        self,
        run_id: str,
        skill_ids: list[str],
        skill_runs: list[dict[str, Any]],
    ) -> None:
        task = asyncio.create_task(
            self._execute_run(run_id, skill_ids, skill_runs),
            name=f"chat-run-{run_id}",
        )
        self._tasks[run_id] = task

    async def _publish_confirmation_required(
        self,
        run_id: str,
        skill_runs: list[dict[str, Any]],
    ) -> None:
        await self.event_broker.publish(
            run_id,
            "confirmation.required",
            {
                "runId": run_id,
                "skillRuns": skill_runs,
                "message": "所选 Skill 需要确认后才能执行",
            },
        )

    async def cancel_run(self, run_id: str) -> bool:
        run = self.repository.get_run(run_id)
        if run is None:
            return False
        task = self._tasks.get(run_id)
        if task and not task.done():
            task.cancel()
            return True
        if run.status in {"QUEUED", "RUNNING", "WAITING_CONFIRMATION"}:
            if self.plugin_service is not None:
                skill_runs = self.plugin_service.list_skill_runs_for_chat_run(
                    run_id, []
                )
                self.plugin_service.set_skill_runs_status(
                    [str(item["id"]) for item in skill_runs], "CANCELLED"
                )
            self.repository.finish_run(run_id, status="CANCELLED")
            await self.event_broker.publish(run_id, "run.cancelled", {"runId": run_id})
            await self.event_broker.finish(run_id)
        return True

    async def confirm_run(self, run_id: str, accepted: bool) -> dict[str, Any] | None:
        run = self.repository.get_run(run_id)
        if run is None or run.status != "WAITING_CONFIRMATION":
            return None
        if not accepted:
            self.repository.finish_run(
                run_id,
                status="REJECTED",
                error_code="SKILL_CONFIRMATION_REJECTED",
                error_message="用户拒绝执行所选 Skill",
            )
            if self.plugin_service is not None:
                skill_runs = self.plugin_service.list_skill_runs_for_chat_run(
                    run_id, []
                )
                self.plugin_service.set_skill_runs_status(
                    [str(item["id"]) for item in skill_runs], "REJECTED"
                )
            await self.event_broker.publish(
                run_id,
                "confirmation.rejected",
                {"runId": run_id, "message": "已取消 Skill 执行"},
            )
            await self.event_broker.finish(run_id)
            return self.get_run(run_id)
        if self.permission_policy is None or self.plugin_service is None:
            raise ValueError("Skill permission policy is not configured")
        evaluations = self.permission_policy.evaluate(list(run.skill_ids))
        skill_runs = self.plugin_service.list_skill_runs_for_chat_run(run_id, evaluations)
        self.repository.update_run(
            run_id,
            {
                "status": "QUEUED",
                "error_code": None,
                "error_message": None,
            },
        )
        self.plugin_service.set_skill_runs_status(
            [str(item["id"]) for item in skill_runs], "QUEUED"
        )
        self._schedule_run(run_id, list(run.skill_ids), skill_runs)
        await self.event_broker.publish(
            run_id,
            "confirmation.accepted",
            {"runId": run_id, "message": "已确认，开始执行 Skill"},
        )
        return self.get_run(run_id)

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        run = self.repository.get_run(run_id)
        return self.run_dict(run) if run else None

    def stream_events(
        self, run_id: str, after_event_id: int = 0
    ) -> AsyncIterator[ChatStreamEvent | None]:
        return self.event_broker.subscribe(run_id, after_event_id)

    async def _execute_run(
        self,
        run_id: str,
        skill_ids: list[str],
        skill_runs: list[dict[str, Any]],
    ) -> None:
        skill_run_ids = [str(item["id"]) for item in skill_runs]
        skill_tool_calls: dict[str, list[dict[str, Any]]] = {
            str(item["id"]): [] for item in skill_runs
        }
        try:
            run = self.repository.update_run(
                run_id, {"status": "RUNNING", "started_at": utcnow()}
            )
            if run is None or run.model_configuration_id is None:
                raise RuntimeError("chat run is missing its model configuration")
            if self.plugin_service is not None and skill_run_ids:
                self.plugin_service.start_skill_runs(skill_run_ids)
                for item in skill_runs:
                    await self.event_broker.publish(
                        run_id,
                        "skill.started",
                        {
                            "skillRunId": item["id"],
                            "pluginId": item["pluginId"],
                            "skillId": item["skillId"],
                        },
                    )
            messages = self.repository.list_messages(run.conversation_id)
            model_info = self.agent.get_model_info(run.model_configuration_id)
            context_tokens = 256 + sum(
                (message.token_count or estimate_tokens(message.content)) + 8
                for message in messages
            )
            await self.event_broker.publish(
                run_id,
                "run.started",
                {
                    "runId": run_id,
                    "conversationId": run.conversation_id,
                    "modelConfigurationId": run.model_configuration_id,
                    "webSearchEnabled": run.web_search_enabled,
                    "skillIds": skill_ids,
                },
            )
            await self.event_broker.publish(
                run_id,
                "context.updated",
                {
                    "estimatedTokens": context_tokens,
                    "contextWindow": model_info.context_window,
                    "compressionContextWindow": model_info.compression_context_window,
                },
            )

            streamed_content = ""
            final_content = ""
            resource_parts: list[ChatContentPart] = []
            resource_urls: set[str] = set()
            async for event in self.agent.stream_reply(
                run.model_configuration_id,
                messages,
                run.web_search_enabled,
                skill_ids,
            ):
                if event.type == "message.delta":
                    streamed_content += str(event.data.get("delta", ""))
                    await self.event_broker.publish(run_id, event.type, event.data)
                elif event.type == "agent.completed":
                    final_content = str(event.data.get("content", "")).strip()
                elif event.type == "tool.started":
                    tool_call_id = str(event.data.get("toolCallId", ""))
                    tool_name = str(event.data.get("toolName", "unknown"))
                    self.repository.start_tool_invocation(
                        run_id,
                        tool_call_id,
                        tool_name,
                    )
                    for item in skill_runs:
                        if tool_name in item.get("tools", []):
                            skill_tool_calls[str(item["id"])].append(
                                {
                                    "toolCallId": tool_call_id,
                                    "toolName": tool_name,
                                    "status": "RUNNING",
                                }
                            )
                    await self.event_broker.publish(run_id, event.type, event.data)
                elif event.type == "tool.completed":
                    metadata = event.data.get("metadata")
                    if isinstance(metadata, dict):
                        for raw_part in metadata.get("resources", []):
                            if not isinstance(raw_part, dict):
                                continue
                            part = ChatContentPart.from_dict(raw_part)
                            source = part.source_url or part.url or ""
                            if part.type == "search_result" and source and source not in resource_urls:
                                resource_urls.add(source)
                                resource_parts.append(part)
                    status_value = str(event.data.get("status", "UNKNOWN"))
                    summary = (
                        json.dumps(metadata, ensure_ascii=False)[:2000]
                        if isinstance(metadata, dict) and metadata
                        else None
                    )
                    self.repository.finish_tool_invocation(
                        run_id,
                        str(event.data.get("toolCallId", "")),
                        status_value,
                        result_summary=summary,
                        error_message=(
                            "工具调用失败" if "error" in status_value.lower() else None
                        ),
                    )
                    tool_call_id = str(event.data.get("toolCallId", ""))
                    for calls in skill_tool_calls.values():
                        for call in calls:
                            if call["toolCallId"] == tool_call_id:
                                call["status"] = status_value
                                if summary:
                                    call["resultSummary"] = summary
                    await self.event_broker.publish(run_id, event.type, event.data)
                else:
                    await self.event_broker.publish(run_id, event.type, event.data)

            content = final_content or streamed_content.strip()
            if not content:
                raise RuntimeError("model returned an empty response")
            assistant_parts = (*split_assistant_content(content), *resource_parts)
            assistant_message = self.repository.append_message(
                run.conversation_id,
                "ASSISTANT",
                content,
                parts=list(assistant_parts),
                token_count=estimate_tokens(content),
                metadata={
                    "runId": run_id,
                    "modelConfigurationId": run.model_configuration_id,
                },
            )
            completed = self.repository.finish_run(
                run_id,
                status="COMPLETED",
                assistant_message_id=assistant_message.id,
            )
            if self.plugin_service is not None:
                for item in skill_runs:
                    skill_run_id = str(item["id"])
                    self.plugin_service.finish_skill_run(
                        skill_run_id,
                        status="COMPLETED",
                        tool_calls=skill_tool_calls[skill_run_id],
                    )
                    await self.event_broker.publish(
                        run_id,
                        "skill.completed",
                        {"skillRunId": skill_run_id},
                    )
            await self.event_broker.publish(
                run_id,
                "message.completed",
                {
                    "runId": run_id,
                    "message": self.message_dict(assistant_message),
                    "run": self.run_dict(completed) if completed else None,
                },
            )
        except asyncio.CancelledError:
            self.repository.finish_run(run_id, status="CANCELLED")
            if self.plugin_service is not None:
                for skill_run_id in skill_run_ids:
                    self.plugin_service.finish_skill_run(
                        skill_run_id,
                        status="CANCELLED",
                        tool_calls=skill_tool_calls[skill_run_id],
                    )
            await self.event_broker.publish(run_id, "run.cancelled", {"runId": run_id})
            raise
        except Exception as error:  # noqa: BLE001 - terminal run boundary
            self.repository.finish_run(
                run_id,
                status="FAILED",
                error_code=error.__class__.__name__,
                error_message=str(error)[:500],
            )
            if self.plugin_service is not None:
                for skill_run_id in skill_run_ids:
                    self.plugin_service.finish_skill_run(
                        skill_run_id,
                        status="FAILED",
                        tool_calls=skill_tool_calls[skill_run_id],
                        error_message=str(error)[:500],
                    )
                    await self.event_broker.publish(
                        run_id,
                        "skill.failed",
                        {"skillRunId": skill_run_id, "message": "Skill 执行失败"},
                    )
            await self.event_broker.publish(
                run_id,
                "run.failed",
                {
                    "runId": run_id,
                    "message": "模型调用失败，请检查模型配置、网络连接或服务状态",
                },
            )
        finally:
            await self.event_broker.finish(run_id)
            self._tasks.pop(run_id, None)

    @staticmethod
    def conversation_dict(item: ChatConversation) -> dict[str, Any]:
        return {
            "id": item.id,
            "title": item.title,
            "summary": item.summary,
            "status": item.status,
            "modelConfigurationId": item.model_configuration_id,
            "messageCount": item.message_count,
            "lastMessageAt": item.last_message_at,
            "createdAt": item.created_at,
            "updatedAt": item.updated_at,
        }

    @staticmethod
    def message_dict(item: ChatMessage) -> dict[str, Any]:
        parts = normalize_parts(
            item.parts,
            item.content,
            assistant=item.role == "ASSISTANT",
        )
        return {
            "id": item.id,
            "conversationId": item.conversation_id,
            "sequence": item.sequence,
            "role": item.role,
            "content": item.content,
            "parts": [part.to_dict() for part in parts],
            "status": item.status,
            "tokenCount": item.token_count,
            "metadata": item.metadata,
            "createdAt": item.created_at,
        }

    @staticmethod
    def run_dict(item: ChatRun) -> dict[str, Any]:
        return {
            "id": item.id,
            "conversationId": item.conversation_id,
            "modelConfigurationId": item.model_configuration_id,
            "userMessageId": item.user_message_id,
            "assistantMessageId": item.assistant_message_id,
            "status": item.status,
            "webSearchEnabled": item.web_search_enabled,
            "skillIds": list(item.skill_ids),
            "promptTokens": item.prompt_tokens,
            "completionTokens": item.completion_tokens,
            "errorCode": item.error_code,
            "errorMessage": item.error_message,
            "startedAt": item.started_at,
            "finishedAt": item.finished_at,
            "createdAt": item.created_at,
            "updatedAt": item.updated_at,
        }
