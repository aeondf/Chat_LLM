import uuid

import redis.asyncio as redis
from fastapi import FastAPI, Request
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from llmchat.api.routes import conversation, health, search
from llmchat.config import settings
from llmchat.llm.openai_client import OpenAIClient
from llmchat.logging_config import configure_logging, request_id_var
from llmchat.memory.redis_client import RedisShortTermMemory
from llmchat.rag.openai_embedder import OpenAIEmbedderClient
from llmchat.rag.qdrant_store import QdrantVectorStorage
from llmchat.services.chat_service import ChatService
from llmchat.storage.postgres_client import PostgresStorage

EMBEDDING_MODEL = "text-embedding-3-small"
COLLECTION_NAME = "alfa-bank"


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="LLM CHAT")

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request_id_var.set(str(uuid.uuid4()))
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id_var.get()
        return response

    llm_client = OpenAIClient(
        client=AsyncOpenAI(api_key=settings.openai_api_key, timeout=30.0, max_retries=3),
        model="gpt-4o-mini",
    )
    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(engine)
    storage = PostgresStorage(select_factory=session_factory)

    redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    memory = RedisShortTermMemory(client=redis_client, window_size=settings.stm_window_size)

    embedder = OpenAIEmbedderClient(
        client=AsyncOpenAI(api_key=settings.openai_api_key),
        model=EMBEDDING_MODEL,
    )
    vector_storage = QdrantVectorStorage(
        client=AsyncQdrantClient(url=settings.qdrant_url),
        collection_name=COLLECTION_NAME,
    )

    app.state.chat_service = ChatService(
        llm_client=llm_client,
        storage=storage,
        memory=memory,
        embedder=embedder,
        vector_storage=vector_storage,
    )
    app.state.embedder = embedder
    app.state.vector_storage = vector_storage

    app.include_router(health.router)
    app.include_router(conversation.router)
    app.include_router(search.router)

    return app


app = create_app()
