from llmchat.models import Message


class StorageClient:
    def __init__(self) -> None:
        self._history: dict[str, dict[str, list[Message]]] = {}

    async def get_chat_history(self, user_id: str, conversational_id: str) -> list[Message]:
        return self._history.get(user_id, {}).get(conversational_id, [])

    async def add_message(self, user_id: str, conversational_id: str, message: Message) -> None:
        self._history.setdefault(user_id, {}).setdefault(conversational_id, []).append(message)
