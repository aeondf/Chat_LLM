from sqlalchemy import select

from llmchat.models import Message
from llmchat.storage.orm import MessageRecord


class PostgresStorage:
    def __init__(self, select_factory):
        self._session_factory = select_factory

    async def get_chat_history(self, user_id: str, conversational_id: str) -> list[Message]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(MessageRecord)
                .where(MessageRecord.user_id == user_id)
                .where(MessageRecord.conversation_id == conversational_id)
                .order_by(MessageRecord.created_at)
            )
            rows = result.scalars().all()
            return [Message(role=r.role, content=r.content) for r in rows]

    async def add_message(self, user_id: str, conversational_id: str, message: Message) -> None:
        async with self._session_factory() as session:
            session.add(
                MessageRecord(
                    user_id=user_id,
                    conversation_id=conversational_id,
                    role=message.role,
                    content=message.content,
                )
            )
            await session.commit()
