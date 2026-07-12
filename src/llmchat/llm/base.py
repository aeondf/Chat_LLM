from typing import Literal, Protocol

from pydantic import BaseModel

Role = Literal["system", "user", "assistant"]


class Message(BaseModel):
    role: Role
    content: str


class LLMClient(Protocol):
    async def respond(self, history: list[Message]) -> Message: ...
