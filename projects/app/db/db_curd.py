from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from app.db.model import Messages, Conversations, User, Base
from datetime import datetime, timezone
from sqlalchemy import select, func
from fastapi import HTTPException


async def get_conversation_messages(
        db: AsyncSession,
        conversation_id: int,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
) -> list[Messages]:
    # 检验会话存在且属于该用户
    conv = await db.scalar(
        select(Conversations)
        .where(
            Conversations.user_id == user_id,
            Conversations.id == conversation_id,
        )
    )
    if conv is None:
        raise HTTPException(404, "会话不存在或无权访问")

    # 查所有历史消息
    stmt = (
        select(Messages)
        .where(
            Messages.conversation_id == conversation_id
        )
        .order_by(Messages.id)
        .limit(limit)
        .offset(offset)
    )
    result = await db.scalars(stmt)
    return list(result.all())


async def init_db(
        engine: AsyncEngine
):
    print("正在连接数据库并异步建表...")

    # 开启异步事务连接
    async with engine.begin() as conn:
        # run_sync 桥接
        # Base.metadata.create_all 是同步的，所以要用 await conn.run_sync 包装它
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    print("异步数据库表创建成功！")

    # 关闭连接池
    await engine.dispose()


async def create_user(db: AsyncSession, user_name: str, user_email: str) -> User:
    user = User(user_name=user_name, email=user_email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def create_conversation(db: AsyncSession, user_id: int, title: str) -> Conversations:
    conv = Conversations(user_id=user_id, title=title)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def create_messages(db: AsyncSession, conv_id: str, role, content):
    m = Messages(conversation_id=conv_id, role=role, content=content)
    db.add(m)
    conv = await db.get(Conversations, conv_id)
    conv.update_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(m)
    return m


async def get_user_all_conversation(db: AsyncSession, user_id: int):
    stmt = (
        select(Conversations)
        .where(Conversations.user_id == user_id)
        .order_by(Conversations.id)
    )
    return list((await db.scalars(stmt)).all())


async def get_conversation_all_messages(db: AsyncSession,conv_id: int):
    stmt = (
        select(Messages)
        .where(Messages.conversation_id == conv_id)
        .order_by(Messages.id)
    )
    return list((await db.scalars(stmt)).all())


async def delete_conversation(db:AsyncSession, conv_id: int):
    conv = await db.get(Conversations, conv_id)
    if conv is None:
        return False
    await db.delete(conv)
    await db.commit()
    return True


async def count_messages(db: AsyncSession,conv_id: int):
    stmt = (
        select(func.count())
        .select_from(Messages)
        .where(Messages.conversation_id == conv_id)
    )
    return (await db.scalar(stmt)) or 0
