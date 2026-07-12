from fastapi import FastAPI
from openai import AsyncOpenAI

from llmchat.api.routes import health
from llmchat.api.routes import conversation
from llmchat.config import settings
from llmchat.llm.openai_client import OpenAIClient
from llmchat.services.chat_service import ChatService
from llmchat.storage.storage_client import StorageClient


def create_app() -> FastAPI:
    app = FastAPI(title="LLM CHAT")

    llm_client = OpenAIClient(
        client=AsyncOpenAI(api_key=settings.openai_api_key),
        model="gpt-4o-mini",
    )
    storage = StorageClient()
    app.state.chat_service = ChatService(
        llm_client=llm_client, 
        storage=storage
    )

    app.include_router(health.router)
    app.include_router(conversation.router)
    return app


app = create_app()
