import logging
from collections.abc import AsyncIterator

from llmchat.llm.base import LLMClient
from llmchat.memory.base import ShortTermMemory
from llmchat.memory.models import STMContext
from llmchat.models import Message
from llmchat.rag.base import Embedder, VectorStorage
from llmchat.storage.base import Storage

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(
        self,
        llm_client: LLMClient,
        storage: Storage,
        memory: ShortTermMemory,
        embedder: Embedder,
        vector_storage: VectorStorage,
    ) -> None:
        self._responder = llm_client
        self._storage = storage
        self._memory = memory
        self._embedder = embedder
        self._vector_storage = vector_storage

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

        logger.info(
            "summarizing evicted message user_id=%s conversation_id=%s evicted_role=%s",
            user_id,
            conversational_id,
            evicted.role,
        )
        context = await self._memory.get_context(user_id, conversational_id)
        updated_summary = await self._responder.summarize(context.summary, evicted)
        await self._memory.set_summary(user_id, conversational_id, updated_summary)

    async def send_message(self, user_id: str, conversational_id: str, text: str) -> Message:
        logger.info(
            "send_message start user_id=%s conversation_id=%s text_len=%d",
            user_id,
            conversational_id,
            len(text),
        )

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

        logger.info(
            "send_message done user_id=%s conversation_id=%s reply_len=%d",
            user_id,
            conversational_id,
            len(reply.content),
        )

        return reply

    async def send_message_with_rag(
        self, user_id: str, conversational_id: str, text: str
    ) -> Message:
        logger.info(
            "send_message_with_rag start user_id=%s conversation_id=%s text_len=%d",
            user_id,
            conversational_id,
            len(text),
        )

        context = await self._memory.get_context(user_id, conversational_id)
        history_for_llm = self._build_history_for_llm(context)

        query_embedding = await self._embedder.embed(text)
        chunks = await self._vector_storage.search(query_embedding, top_k=3)
        if chunks:
            logger.info(
                "rag retrieved chunks user_id=%s conversation_id=%s chunk_count=%d",
                user_id,
                conversational_id,
                len(chunks),
            )
            knowledge_message = Message(
                role="system",
                content="Используй эту информацию если она релевантна по запросу:\n"
                + "\n---\n".join(chunk.content for chunk in chunks),
            )
            history_for_llm = [knowledge_message, *history_for_llm]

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

        logger.info(
            "send_message_with_rag done user_id=%s conversation_id=%s reply_len=%d",
            user_id,
            conversational_id,
            len(reply.content),
        )

        return reply

    async def stream_message(
        self, user_id: str, conversational_id: str, text: str
    ) -> AsyncIterator[str]:
        logger.info(
            "stream_message start user_id=%s conversation_id=%s text_len=%d",
            user_id,
            conversational_id,
            len(text),
        )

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

        logger.info(
            "stream_message done user_id=%s conversation_id=%s reply_len=%d",
            user_id,
            conversational_id,
            len(full_reply.content),
        )
