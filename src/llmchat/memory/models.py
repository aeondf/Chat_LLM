from pydantic import BaseModel

from llmchat.models import Message


class STMContext(BaseModel):
    summary: str | None
    recent: list[Message]
