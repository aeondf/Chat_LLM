from openai import AsyncOpenAI

from llmchat.llm.base import Message


class OpenAIClient:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def respond(self, history: list[Message]) -> Message:
        response = await self._client.chat.completions.create(
            model=self._model, messages=[m.model_dump() for m in history]
        )

        text = response.choices[0].message.content
        return Message(role="assistant", content=text)
