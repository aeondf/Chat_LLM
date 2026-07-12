from fastapi import FastAPI

from llmchat.api.routes import health


def create_app() -> FastAPI:
    app = FastAPI(title="LLM CHAT")
    app.include_router(health.router)
    return app


app = create_app()
