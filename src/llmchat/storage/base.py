from typing import Protocol

from llmchat.models import Message


class Storage(Protocol):
    async def get_chat_history(
        self, user_id: str, conversational_id: str
    ) -> list[Message]: ...

    async def add_message(
        self, user_id: str, conversational_id: str, message: Message
    ) -> None: ...
