from fastapi import FastAPI
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from llmchat.api.routes import conversation, health
from llmchat.config import settings
from llmchat.llm.openai_client import OpenAIClient
from llmchat.services.chat_service import ChatService
from llmchat.storage.postgres_client import PostgresStorage


def create_app() -> FastAPI:
    app = FastAPI(title="LLM CHAT")

    llm_client = OpenAIClient(
        client=AsyncOpenAI(api_key=settings.openai_api_key, timeout=30.0, max_retries=3),
        model="gpt-4o-mini",
    )
    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(engine)
    storage = PostgresStorage(select_factory=session_factory)
    app.state.chat_service = ChatService(llm_client=llm_client, storage=storage)

    app.include_router(health.router)
    app.include_router(conversation.router)
    return app


app = create_app()
