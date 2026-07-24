from openai import AsyncOpenAI


class OpenAIEmbedderClient:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def embed(self, text: str) -> list[float]:
        embeded_text = await self._client.embeddings.create(model=self._model, input=text)

        return embeded_text.data[0].embedding
