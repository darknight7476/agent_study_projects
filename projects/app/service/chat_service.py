"""
聊天业务实现，提供给api接口调用
"""
from fastapi import HTTPException
from openai import AsyncOpenAI
from app.core.config import settings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.model import Conversations, Messages



client = AsyncOpenAI(
    api_key= settings.DEEPSEEK_API_KEY,
    base_url=settings.DEEPSEEK_URL,
    timeout=60
)


async def call_deepseek(
        messages
):
    response = await client.chat.completions.create(
        model = messages.model,
        messages=[msg.model_dump() for msg in messages.messages],
        stream=False,
        max_tokens=messages.max_tokens,
        temperature=messages.temperature,
        extra_body={'thinking': messages.thinking},
    )
    return response

async def call_deepseek_stream(
        messages
):
    stream =  await client.chat.completions.create(
        model=messages.model,
        messages=[msg.model_dump() for msg in messages.messages],
        stream=True,
        max_tokens=messages.max_tokens,
        temperature=messages.temperature,
        extra_body={'thinking': messages.thinking},
    )
    try:
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content, chunk.model
    finally:
        await stream.close()




async def chat_with_history(
    db: AsyncSession,
    user_id: int,
    conversation_id: int,
    message: str,
):
    # 1. 校验会话归属 —— 这里可以直接复用阶段1的函数拿历史消息，
    #    一次查询同时完成"校验 + 取上下文"，不用查两遍
    messages = await get_conversation_messages(db, conversation_id, user_id)


