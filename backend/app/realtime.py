import asyncio
from collections.abc import AsyncIterator


class SSEBroadcaster:
    def __init__(self) -> None:
        self.connections: list[asyncio.Queue[dict]] = []

    async def subscribe(self) -> asyncio.Queue[dict]:
        queue: asyncio.Queue[dict] = asyncio.Queue()
        self.connections.append(queue)
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[dict]) -> None:
        if queue in self.connections:
            self.connections.remove(queue)

    async def broadcast(self, event: dict) -> None:
        for queue in list(self.connections):
            await queue.put(event)

    async def stream(self, queue: asyncio.Queue[dict]) -> AsyncIterator[dict]:
        while True:
            yield await queue.get()


broadcaster = SSEBroadcaster()
