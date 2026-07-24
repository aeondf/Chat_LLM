from qdrant_client import AsyncQdrantClient
from qdrant_client.models import PointStruct

from llmchat.rag.models import Chunk


class QdrantVectorStorage:
    def __init__(self, client: AsyncQdrantClient, collection_name: str) -> None:
        self._client = client
        self._collection_name = collection_name

    async def add_chunk(self, chunk_id: str, text: str, embedding: list[float]) -> None:
        await self._client.upsert(
            collection_name=self._collection_name,
            points=[PointStruct(id=chunk_id, vector=embedding, payload={"content": text})],
        )
        return None

    async def search(self, query_embedding: list[float], top_k: int) -> list[Chunk]:
        response = await self._client.query_points(
            collection_name=self._collection_name,
            query=query_embedding,
            limit=top_k,
        )

        result: list[Chunk] = []

        for point in response.points:
            result.append(Chunk(id=point.id, content=point.payload["content"]))

        return result
