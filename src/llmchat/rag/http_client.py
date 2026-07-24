import httpx

from llmchat.rag.models import Chunk


class HttpRagClient:
    def __init__(self, client: httpx.AsyncClient, base_url: str) -> None:
        self._client = client
        self._base_url = base_url

    async def retrieve(self, query: str, top_k: int) -> list[Chunk]:
        response = await self._client.post(
            f"{self._base_url}/search", json={"query": query, "top_k": top_k}
        )
        response.raise_for_status()
        return [Chunk(**item) for item in response.json()]
