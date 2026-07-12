from pydantic import BaseModel, Field

from llmchat.models import Role


class MessageIn(BaseModel):
    content: str = Field(min_length=1)


class MessageOut(BaseModel):
    author: Role
    content: str
