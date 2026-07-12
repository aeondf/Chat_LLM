from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from llmchat.models import Message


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

    async def stream_respond(self, history: list[Message]) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=[m.model_dump() for m in history],
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta is not None:
                yield delta
