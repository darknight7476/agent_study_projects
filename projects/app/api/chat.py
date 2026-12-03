"""
聊天接口
"""
"""
chat-v1未做持久化记录 已弃用

from fastapi.sse import EventSourceResponse, ServerSentEvent
from app.schemas.chat_v1 import ChatResponse, ChatRequest
from fastapi import APIRouter, HTTPException
from collections.abc import AsyncIterable
from openai import AsyncOpenAI
import os

router = APIRouter()

# 2.初始化deepseek
client = AsyncOpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    timeout=60
)


# 3. 实现聊天接口
@router.post('/api/chat', response_model=ChatResponse)
async def deepseek_chat(messages: ChatRequest):
    try:
        response = await client.chat.completions.create(
            model=messages.model,
            messages=[msg.model_dump() for msg in messages.messages],
            stream=False,
            max_tokens=messages.max_tokens,
            temperature=messages.temperature,
            extra_body={'thinking': messages.thinking},
        )
        content = response.choices[0].message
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


@router.post('/api/chat/stream', response_class=EventSourceResponse)
async def deepseek_chat_stream(messages: ChatRequest) -> AsyncIterable[ServerSentEvent]:
    stream = None
    try:
        stream = await client.chat.completions.create(
            model=messages.model,
            messages=[msg.model_dump() for msg in messages.messages],
            stream=True,
            max_tokens=messages.max_tokens,
            temperature=messages.temperature,
            extra_body={'thinking': messages.thinking},
        )
        async for chunk in stream:
            if not chunk.choices:
                continue

            content = chunk.choices[0].delta.content

            if content:
                result = ChatResponse(
                    model=chunk.model,
                    content=content
                )
                yield ServerSentEvent(
                    raw_data=result.model_dump_json(exclude_none=True),
                    event="message"
                )
        yield ServerSentEvent(
            raw_data="[DONE]"
        )
    except Exception as e:
        yield ServerSentEvent(
            data={"message": f"error:{str(e)}"},
            event="error"
        )

    finally:
        if stream is not None:
            await stream.close()
"""

from fastapi import APIRouter

router = APIRouter()