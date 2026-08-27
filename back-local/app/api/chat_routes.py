"""General chat conversation, run and SSE endpoints."""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.api.response import ApiResponse
from app.application.chat_run_service import ChatRunService
from app.domain.entities.chat import ChatContentPart
from app.infrastructure.providers.model_runtime_factory import ChatModelConfigurationError

router = APIRouter(prefix="/chat", tags=["general-chat"])


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="新会话", min_length=1, max_length=160)
    modelConfigurationId: str | None = Field(default=None, max_length=36)


class ConversationUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    modelConfigurationId: str | None = Field(default=None, max_length=36)


class ChatContentPartRequest(BaseModel):
    type: Literal["text", "document", "code", "image", "video", "file", "search_result"]
    content: str | None = Field(default=None, max_length=2_000_000)
    format: str | None = Field(default=None, max_length=40)
    language: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, max_length=260)
    attachmentId: str | None = Field(default=None, max_length=36)
    resourceId: str | None = Field(default=None, max_length=36)
    url: str | None = Field(default=None, max_length=4096)
    thumbnailUrl: str | None = Field(default=None, max_length=4096)
    mimeType: str | None = Field(default=None, max_length=120)
    sizeBytes: int | None = Field(default=None, ge=0)
    width: int | None = Field(default=None, ge=1)
    height: int | None = Field(default=None, ge=1)
    durationSeconds: float | None = Field(default=None, ge=0)
    alt: str | None = Field(default=None, max_length=1000)
    resultKind: Literal["article", "image", "video"] | None = None
    sourceName: str | None = Field(default=None, max_length=200)
    sourceUrl: str | None = Field(default=None, max_length=4096)
    snippet: str | None = Field(default=None, max_length=4000)
    publishedAt: str | None = Field(default=None, max_length=80)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatRunRequest(BaseModel):
    content: str = Field(default="", max_length=200_000)
    parts: list[ChatContentPartRequest] = Field(default_factory=list, max_length=64)
    modelConfigurationId: str = Field(min_length=1, max_length=36)
    webSearchEnabled: bool = False
    skillIds: list[str] = Field(default_factory=list, max_length=16)
    skillConfirmationAccepted: bool = False


class ChatRunConfirmationRequest(BaseModel):
    accepted: bool = True


def get_service() -> ChatRunService:
    from app.main import chat_run_service

    return chat_run_service


ChatService = Annotated[ChatRunService, Depends(get_service)]


@router.get("/conversations", response_model=ApiResponse[list[dict[str, Any]]])
def list_conversations(
    service: ChatService,
) -> ApiResponse[list[dict[str, Any]]]:
    return ApiResponse.success(service.list_conversations())


@router.post(
    "/conversations",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    request: ConversationCreateRequest,
    service: ChatService,
) -> ApiResponse[dict[str, Any]]:
    try:
        conversation = service.create_conversation(
            request.title, request.modelConfigurationId
        )
    except ChatModelConfigurationError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(conversation, "conversation created")


@router.patch(
    "/conversations/{conversation_id}", response_model=ApiResponse[dict[str, Any]]
)
def update_conversation(
    conversation_id: str,
    request: ConversationUpdateRequest,
    service: ChatService,
) -> ApiResponse[dict[str, Any]]:
    values: dict[str, Any] = {}
    if request.title is not None:
        values["title"] = request.title.strip()
    if request.modelConfigurationId is not None:
        values["model_configuration_id"] = request.modelConfigurationId
    try:
        conversation = service.update_conversation(conversation_id, values)
    except ChatModelConfigurationError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="conversation not found")
    return ApiResponse.success(conversation, "conversation updated")


@router.delete(
    "/conversations/{conversation_id}", response_model=ApiResponse[bool]
)
async def delete_conversation(
    conversation_id: str,
    service: ChatService,
) -> ApiResponse[bool]:
    if not await service.delete_conversation(conversation_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="conversation not found")
    return ApiResponse.success(True, "conversation deleted")


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[list[dict[str, Any]]],
)
def list_messages(
    conversation_id: str,
    service: ChatService,
) -> ApiResponse[list[dict[str, Any]]]:
    messages = service.list_messages(conversation_id)
    if messages is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="conversation not found")
    return ApiResponse.success(messages)


@router.post(
    "/conversations/{conversation_id}/runs",
    response_model=ApiResponse[dict[str, Any]],
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_run(
    conversation_id: str,
    request: ChatRunRequest,
    service: ChatService,
) -> ApiResponse[dict[str, Any]]:
    try:
        result = service.start_run(
            conversation_id,
            request.modelConfigurationId,
            request.content,
            request.webSearchEnabled,
            [ChatContentPart.from_dict(part.model_dump()) for part in request.parts],
            request.skillIds,
            request.skillConfirmationAccepted,
        )
    except LookupError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ChatModelConfigurationError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    return ApiResponse.success(result, "chat run accepted")


@router.get("/runs/{run_id}/events")
async def stream_run_events(
    run_id: str,
    request: Request,
    service: ChatService,
) -> StreamingResponse:
    if service.get_run(run_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="chat run not found")

    last_event_id = request.headers.get("last-event-id", "0")
    after_event_id = int(last_event_id) if last_event_id.isdigit() else 0

    async def stream():
        async for event in service.stream_events(run_id, after_event_id):
            if event is None:
                yield ": heartbeat\n\n"
                continue
            payload = json.dumps(jsonable_encoder(event.data), ensure_ascii=False)
            yield f"id: {event.id}\nevent: {event.type}\ndata: {payload}\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/runs/{run_id}", response_model=ApiResponse[dict[str, Any]])
def get_run(
    run_id: str,
    service: ChatService,
) -> ApiResponse[dict[str, Any]]:
    result = service.get_run(run_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="chat run not found")
    return ApiResponse.success(result)


@router.post("/runs/{run_id}/cancel", response_model=ApiResponse[bool])
async def cancel_run(
    run_id: str,
    service: ChatService,
) -> ApiResponse[bool]:
    if not await service.cancel_run(run_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="chat run not found")
    return ApiResponse.success(True, "chat run cancelled")


@router.post("/runs/{run_id}/confirm", response_model=ApiResponse[dict[str, Any]])
async def confirm_run(
    run_id: str,
    request: ChatRunConfirmationRequest,
    service: ChatService,
) -> ApiResponse[dict[str, Any]]:
    try:
        result = await service.confirm_run(run_id, request.accepted)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="chat run is not waiting for confirmation",
        )
    return ApiResponse.success(result, "chat run confirmation processed")
