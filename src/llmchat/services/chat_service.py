from collections.abc import AsyncIterator

from llmchat.llm.base import LLMClient
from llmchat.models import Message
from llmchat.storage.base import Storage


class ChatService:
    def __init__(self, llm_client: LLMClient, storage: Storage) -> None:
        self._responder = llm_client
        self._storage = storage

    async def send_message(self, user_id: str, conversational_id: str, text: str) -> Message:
        history_for_llm = await self._storage.get_chat_history(
            user_id=user_id, conversational_id=conversational_id
        )
        customer_message = Message(role="user", content=text)
        history_for_llm = history_for_llm + [customer_message]

        reply = await self._responder.respond(history=history_for_llm)

        await self._storage.add_message(
            user_id=user_id,
            conversational_id=conversational_id,
            message=customer_message,
        )
        await self._storage.add_message(
            user_id=user_id,
            conversational_id=conversational_id,
            message=reply,
        )

        return reply

    async def stream_message(
        self, user_id: str, conversational_id: str, text: str
    ) -> AsyncIterator[str]:
        history_for_llm = await self._storage.get_chat_history(
            user_id=user_id, conversational_id=conversational_id
        )
        customer_message = Message(role="user", content=text)
        history_for_llm = history_for_llm + [customer_message]

        collected = []
        async for chunk in self._responder.stream_respond(history_for_llm):
            collected.append(chunk)
            yield chunk

        full_reply = Message(role="assistant", content="".join(collected))

        await self._storage.add_message(
            user_id=user_id,
            conversational_id=conversational_id,
            message=customer_message,
        )
        await self._storage.add_message(
            user_id=user_id,
            conversational_id=conversational_id,
            message=full_reply,
        )
