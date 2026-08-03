from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Any

from app.core.container import get_chat_service
from app.modules.conversation.chat import ChatService


router = APIRouter()


class ChatRequest(BaseModel):
    user_id: str
    message: str
    conversation_id: str | None = None


class AvatarStateResponse(BaseModel):
    status: str
    expression: str
    action: str


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    avatar_state: AvatarStateResponse
    voice_context: dict[str, Any] | None = None


@router.post("/chat", response_model_exclude_none=True)
async def chat(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    result = await service.chat(
        user_id=request.user_id,
        message=request.message,
        conversation_id=request.conversation_id,
    )
    return ChatResponse(
        reply=result.reply,
        conversation_id=result.conversation_id,
        avatar_state=AvatarStateResponse(
            status=result.avatar_state.status,
            expression=result.avatar_state.expression,
            action=result.avatar_state.action,
        ),
        voice_context=(
            result.voice_context.to_dict() if result.voice_context is not None else None
        ),
    )
