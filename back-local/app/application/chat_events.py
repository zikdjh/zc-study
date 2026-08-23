"""In-process SSE event fan-out for active chat runs."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True, frozen=True)
class ChatStreamEvent:
    id: int
    type: str
    data: dict[str, Any]


@dataclass(slots=True)
class _RunChannel:
    history: list[ChatStreamEvent]
    subscribers: set[asyncio.Queue[ChatStreamEvent | None]]
    finished: bool = False


class ChatEventBroker:
    def __init__(self) -> None:
        self._channels: dict[str, _RunChannel] = {}
        self._lock = asyncio.Lock()

    async def publish(self, run_id: str, event_type: str, data: dict[str, Any]) -> None:
        async with self._lock:
            channel = self._channels.setdefault(run_id, _RunChannel([], set()))
            event = ChatStreamEvent(len(channel.history) + 1, event_type, data)
            channel.history.append(event)
            for queue in channel.subscribers:
                queue.put_nowait(event)

    async def finish(self, run_id: str) -> None:
        async with self._lock:
            channel = self._channels.setdefault(run_id, _RunChannel([], set()))
            channel.finished = True
            for queue in channel.subscribers:
                queue.put_nowait(None)

    async def subscribe(
        self, run_id: str, after_event_id: int = 0
    ) -> AsyncIterator[ChatStreamEvent | None]:
        queue: asyncio.Queue[ChatStreamEvent | None] = asyncio.Queue()
        async with self._lock:
            channel = self._channels.setdefault(run_id, _RunChannel([], set()))
            history = [event for event in channel.history if event.id > after_event_id]
            finished = channel.finished
            if not finished:
                channel.subscribers.add(queue)

        for event in history:
            yield event
        if finished:
            return

        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield None
                    continue
                if event is None:
                    return
                yield event
        finally:
            async with self._lock:
                channel = self._channels.get(run_id)
                if channel:
                    channel.subscribers.discard(queue)
