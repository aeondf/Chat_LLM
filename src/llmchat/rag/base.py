from typing import Protocol

from llmchat.rag.models import Chunk


class Embedder(Protocol):
    async def embed(self, text: str) -> list[float]: ...


class VectorStorage(Protocol):
    async def add_chunk(self, chunk_id: str, text: str, embedding: list[float]) -> None: ...
    async def search(self, query_embedding: list[float], top_k: int) -> list[Chunk]: ...


class RagClient(Protocol):
    async def retrieve(self, query: str, top_k: int) -> list[Chunk]: ...
