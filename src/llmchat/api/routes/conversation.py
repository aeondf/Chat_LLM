from fastapi import APIRouter, Depends, Request
from llmchat.schemas.message import MessageIn, MessageOut
from llmchat.services.chat_service import ChatService

router = APIRouter()


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


@router.post("/users/{user_id}/conversations/{conversation_id}/messages")
async def send_message(
    user_id: str,
    conversation_id: str,
    payload: MessageIn,
    chat_service: ChatService = Depends(get_chat_service),  # noqa: B008
) -> MessageOut:
    reply = await chat_service.send_message(
        user_id=user_id, conversational_id=conversation_id, text=payload.content
    )
    return MessageOut(role=reply.role, content=reply.content)
