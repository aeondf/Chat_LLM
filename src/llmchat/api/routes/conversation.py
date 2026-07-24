from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from openai import APIError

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
    try:
        reply = await chat_service.send_message(
            user_id=user_id,
            conversational_id=conversation_id,
            text=payload.content,
        )
    except APIError as exc:
        raise HTTPException(status_code=503, detail="LLM provider is unavailable") from exc

    return MessageOut(role=reply.role, content=reply.content)


@router.post("/users/{user_id}/conversations/{conversation_id}/messages/stream")
async def stream_message(
    user_id: str,
    conversation_id: str,
    payload: MessageIn,
    chat_service: ChatService = Depends(get_chat_service),  # noqa: B008
) -> StreamingResponse:
    async def event_source():
        try:
            async for chunk in chat_service.stream_message(
                user_id=user_id,
                conversational_id=conversation_id,
                text=payload.content,
            ):
                yield f"data: {chunk}\n\n"
        except APIError:
            yield "event: error\ndata: LLM provider is unavailable\n\n"

    return StreamingResponse(event_source(), media_type="text/event-stream")


@router.post("/users/{user_id}/conversations/{conversation_id}/messages/rag")
async def send_message_with_rag(
    user_id: str,
    conversation_id: str,
    payload: MessageIn,
    chat_service: ChatService = Depends(get_chat_service),  # noqa: B008
) -> MessageOut:
    try:
        reply = await chat_service.send_message_with_rag(
            user_id=user_id,
            conversational_id=conversation_id,
            text=payload.content,
        )
    except APIError as exc:
        raise HTTPException(status_code=503, detail="LLM provider is unavailable") from exc
    return MessageOut(role=reply.role, content=reply.content)
