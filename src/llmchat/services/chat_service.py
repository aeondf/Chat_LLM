from collections.abc import AsyncIterator

from llmchat.llm.base import LLMClient
from llmchat.memory.base import ShortTermMemory
from llmchat.memory.models import STMContext
from llmchat.models import Message
from llmchat.storage.base import Storage


class ChatService:
    def __init__(self, llm_client: LLMClient, storage: Storage, memory: ShortTermMemory) -> None:
        self._responder = llm_client
        self._storage = storage
        self._memory = memory

    def _build_history_for_llm(self, context: STMContext) -> list[Message]:
        recent_chronological = list(reversed(context.recent))
        if context.summary is None:
            return recent_chronological

        summary_message = Message(
            role="system",
            content=f"Краткое резюме более ранней части разговора: {context.summary}",
        )
        return [summary_message, *recent_chronological]

    async def _append_and_maybe_summarize(
        self, user_id: str, conversational_id: str, message: Message
    ) -> None:
        evicted = await self._memory.append(user_id, conversational_id, message)
        if evicted is None:
            return

        context = await self._memory.get_context(user_id, conversational_id)
        updated_summary = await self._responder.summarize(context.summary, evicted)
        await self._memory.set_summary(user_id, conversational_id, updated_summary)

    async def send_message(self, user_id: str, conversational_id: str, text: str) -> Message:
        context = await self._memory.get_context(user_id, conversational_id)
        history_for_llm = self._build_history_for_llm(context)

        customer_message = Message(role="user", content=text)
        history_for_llm = history_for_llm + [customer_message]

        reply = await self._responder.respond(history=history_for_llm)

        await self._append_and_maybe_summarize(user_id, conversational_id, customer_message)
        await self._append_and_maybe_summarize(user_id, conversational_id, reply)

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
        context = await self._memory.get_context(user_id, conversational_id)
        history_for_llm = self._build_history_for_llm(context)

        customer_message = Message(role="user", content=text)
        history_for_llm = history_for_llm + [customer_message]

        collected = []
        async for chunk in self._responder.stream_respond(history_for_llm):
            collected.append(chunk)
            yield chunk

        full_reply = Message(role="assistant", content="".join(collected))

        await self._append_and_maybe_summarize(user_id, conversational_id, customer_message)
        await self._append_and_maybe_summarize(user_id, conversational_id, full_reply)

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
