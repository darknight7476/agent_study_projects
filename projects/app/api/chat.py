"""
聊天接口
"""
from app.schemas.chat import ChatResponse, ChatRequest, ChatRequest_History, ChatResponse_History
from app.service.chat_service import call_deepseek_stream,call_deepseek
from fastapi.sse import EventSourceResponse, ServerSentEvent
from fastapi import APIRouter, HTTPException, Depends
from collections.abc import AsyncIterable
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db


router = APIRouter()

# chat-v1 未做持久化记录 已弃用
#  实现聊天接口
@router.post('/chat/raw/chat', response_model=ChatResponse)
async def deepseek_chat(messages: ChatRequest):
    try:
        response = await call_deepseek(messages)
        content = response.choices[0].delta.content
        return ChatResponse(
            model=response.model,
            content=content.content,
            usage_token=response.usage.total_tokens
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"模型调用失败：{str(e)}"
        )


@router.post('/chat/raw/stream', response_class=EventSourceResponse)
async def deepseek_chat_stream(messages: ChatRequest) -> AsyncIterable[ServerSentEvent]:
    try:
        async for piece, model in call_deepseek_stream(messages):
            result = ChatResponse(model=model, content=piece)
            yield ServerSentEvent(
                raw_data=result.model_dump_json(exclude_none=True),
                event="message",
            )
        yield ServerSentEvent(raw_data="[DONE]")
    except Exception as e:
        yield ServerSentEvent(
            data={"message": f"error: {e}"},
            event="error",
        )

# chat-v2 带历史的chat
@router.post('/chat/history/chat', response_model=ChatResponse_History)
async def deepseek_chat_history(messages: ChatRequest_History, db: AsyncSession = Depends(get_db)):
