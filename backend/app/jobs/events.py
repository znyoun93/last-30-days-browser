from __future__ import annotations

import asyncio
from collections import defaultdict


class EventBus:
    def __init__(self):
        self._queues: dict[str, list[asyncio.Queue]] = defaultdict(list)

    def subscribe(self, search_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._queues[search_id].append(queue)
        return queue

    def unsubscribe(self, search_id: str, queue: asyncio.Queue) -> None:
        self._queues[search_id] = [q for q in self._queues[search_id] if q is not queue]

    async def publish(self, search_id: str, event: dict) -> None:
        for queue in list(self._queues.get(search_id, [])):
            await queue.put(event)


event_bus = EventBus()
