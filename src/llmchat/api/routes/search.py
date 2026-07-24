from fastapi import APIRouter, Depends, Request

from llmchat.rag.base import Embedder, VectorStorage
from llmchat.rag.models import Chunk
from llmchat.schemas.search import SearchQuery

router = APIRouter()


def get_embedder(request: Request) -> Embedder:
    return request.app.state.embedder


def get_vector_storage(request: Request) -> VectorStorage:
    return request.app.state.vector_storage


@router.post("/search")
async def search(
    payload: SearchQuery,
    embedder: Embedder = Depends(get_embedder),  # noqa: B008
    vector_storage: VectorStorage = Depends(get_vector_storage),  # noqa: B008
) -> list[Chunk]:
    query_embedding = await embedder.embed(payload.query)
    return await vector_storage.search(query_embedding, top_k=3)
