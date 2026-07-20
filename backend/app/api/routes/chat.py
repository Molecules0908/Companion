from fastapi import APIRouter
from pydantic import BaseModel

from app.core.container import runtime


router = APIRouter()


class ChatRequest(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    response: str


@router.post("/chat")
async def chat(
    request: ChatRequest,
) -> ChatResponse:

    response = await runtime.chat(
        user_id=request.user_id,
        message=request.message,
    )

    return ChatResponse(
        response=response
    )