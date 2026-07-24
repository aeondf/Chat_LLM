from fastapi import FastAPI
from openai import AsyncOpenAI
from pydantic import BaseModel
from qdrant_client import AsyncQdrantClient

from llmchat.config import settings
from llmchat.rag.models import Chunk
from llmchat.rag.openai_embedder import OpenAIEmbedderClient
from llmchat.rag.qdrant_store import QdrantVectorStorage

EMBEDDING_MODEL = "text-embedding-3-small"
COLLECTION_NAME = "alfa-bank"


class SearchQuery(BaseModel):
    query: str
    top_k: int = 3


def create_app() -> FastAPI:
    app = FastAPI(title="RAG Service")

    embedder = OpenAIEmbedderClient(
        client=AsyncOpenAI(api_key=settings.openai_api_key),
        model=EMBEDDING_MODEL,
    )
    vector_storage = QdrantVectorStorage(
        client=AsyncQdrantClient(url=settings.qdrant_url),
        collection_name=COLLECTION_NAME,
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/search")
    async def search(payload: SearchQuery) -> list[Chunk]:
        query_embedding = await embedder.embed(payload.query)
        return await vector_storage.search(query_embedding, top_k=payload.top_k)

    return app


app = create_app()
