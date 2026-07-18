from collections.abc import AsyncIterator
from typing import Protocol

from llmchat.models import Message


class LLMClient(Protocol):
    async def respond(self, history: list[Message]) -> Message: ...
    async def stream_respond(self, history: list[Message]) -> AsyncIterator[str]: ...
    async def summarize(self, existing_summary: str | None, deleted: Message) -> str: ...
