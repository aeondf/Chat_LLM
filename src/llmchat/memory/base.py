from typing import Protocol

from llmchat.memory.models import STMContext
from llmchat.models import Message


class ShortTermMemory(Protocol):
    async def get_context(self, user_id: str, conversation_id: str) -> STMContext: ...
    async def append(
        self, user_id: str, conversation_id: str, message: Message
    ) -> Message | None: ...
    async def set_summary(self, user_id: str, conversation_id: str, summary: str) -> None: ...
