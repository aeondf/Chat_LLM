import redis.asyncio as redis

from llmchat.memory.models import STMContext
from llmchat.models import Message


class RedisShortTermMemory:
    def __init__(self, client: redis.Redis, window_size: int) -> None:
        self._client = client
        self._window_size = window_size

    async def get_context(self, user_id: str, conversation_id: str) -> STMContext:
        key = f"stm:{user_id}:{conversation_id}:recent"
        raw_items = await self._client.lrange(key, 0, -1)
        recent = [Message.model_validate_json(raw) for raw in raw_items]
        summary = await self.get_summary(user_id, conversation_id)
        return STMContext(summary=summary, recent=recent)

    async def append(self, user_id: str, conversation_id: str, message: Message) -> Message | None:
        key = f"stm:{user_id}:{conversation_id}:recent"
        length_before = await self._client.llen(key)

        deleted = None
        if length_before >= self._window_size:
            raw_deleted = await self._client.lindex(key, -1)
            if raw_deleted is not None:
                deleted = Message.model_validate_json(raw_deleted)

        await self._client.lpush(key, message.model_dump_json())
        await self._client.ltrim(key, 0, self._window_size - 1)

        return deleted

    async def get_summary(self, user_id: str, conversation_id: str) -> str | None:
        key = f"stm:{user_id}:{conversation_id}:summary"
        return await self._client.get(key)

    async def set_summary(self, user_id: str, conversation_id: str, summary: str) -> None:
        key = f"stm:{user_id}:{conversation_id}:summary"
        await self._client.set(key, summary)
