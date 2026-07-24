import asyncio
import uuid

from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from llmchat.config import settings
from llmchat.rag.openai_embedder import OpenAIEmbedderClient
from llmchat.rag.qdrant_store import QdrantVectorStorage

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_SIZE = 1536
COLLECTION_NAME = "alfa-bank"
MIN_CHUNK_LENGTH = 20


async def ensure_collection(client: AsyncQdrantClient) -> None:
    if await client.collection_exists(COLLECTION_NAME):
        return
    await client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=EMBEDDING_SIZE, distance=Distance.COSINE),
    )


def load_chunks(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return [chunk.strip() for chunk in text.split("\n\n") if len(chunk.strip()) > MIN_CHUNK_LENGTH]


async def main(chunks: list[str]) -> None:
    openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    qdrant_client = AsyncQdrantClient(url=settings.qdrant_url)

    embedder = OpenAIEmbedderClient(client=openai_client, model=EMBEDDING_MODEL)
    store = QdrantVectorStorage(client=qdrant_client, collection_name=COLLECTION_NAME)

    await ensure_collection(qdrant_client)

    for chunk in chunks:
        embedding = await embedder.embed(chunk)
        await store.add_chunk(str(uuid.uuid4()), chunk, embedding)
        print(f"загружено: {chunk[:50]}...")

    await qdrant_client.close()


if __name__ == "__main__":
    asyncio.run(main(load_chunks("data/alfa_bank_kb.txt")))
