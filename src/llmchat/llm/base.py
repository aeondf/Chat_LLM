from typing import Protocol

from llmchat.models import Message


class LLMClient(Protocol):
    async def respond(self, history: list[Message]) -> Message: ...
