from projects.db.model import Base, User, Conversations, Messages
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from dotenv import load_dotenv
from datetime import datetime, timezone
import asyncio
import os
load_dotenv()

engine = create_async_engine(os.getenv('postgresql_url'))

# expire_on_commit=False 防止 commit 后对象属性过期，导致后续访问触发额外的IO
Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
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


async def create_user(user_name: str, user_email: str) -> User:
    async with Session() as session:
        user = User(user_name=user_name, email=user_email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

async def create_conversation(user_id: int, title: str) -> Conversations:
    async with Session() as session:
        conv = Conversations(user_id=user_id, title=title)
        session.add(conv)
        await session.commit()
        await session.refresh(conv)
        return conv

async def create_messages(conv_id: str, role, content):
    async with Session() as session:
        m = Messages(conversation_id=conv_id, role=role, content=content)
        session.add(m)
        conv = await session.get(Conversations, conv_id)
        conv.update_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(m)
        return m

async def get_user_all_conversation(user_id):
    async with Session() as session:
        stmt = (
            select(Conversations)
            .where(Conversations.user_id == user_id)
            .order_by(Conversations.id)
        )
        return list((await session.scalars(stmt)).all())

async def get_conversation_all_messages(conv_id):
    async with Session() as session:
        stmt = (
            select(Messages)
            .where(Messages.conversation_id == conv_id)
            .order_by(Messages.id)
        )
        return list((await session.scalars(stmt)).all())

async def delete_conversation(conv_id):
    async with Session() as session:
        conv = await session.get(Conversations, conv_id)
        if conv is None:
            return False
        await session.delete(conv)
        await session.commit()
        return True

async def count_messages(conv_id):
    async with Session() as session:
        stmt = (
            select(func.count())
            .select_from(Messages)
            .where(Messages.conversation_id == conv_id)
        )
        return (await session.scalar(stmt)) or 0

async def main():

    await init_db()
    # 1. 创建用户
    user = await create_user("alice", "alice@example.com")
    print(f"[1] 创建用户: id={user.id}, name={user.user_name}")

    # 2. 创建两个会话
    c1 = await create_conversation(user.id, "会话一")
    c2 = await create_conversation(user.id, "会话二")
    print(f"[2] 创建会话: c1.id={c1.id}, c2.id={c2.id}")

    # 3. 第一个会话插入 3 条消息
    await create_messages(c1.id, "user", "你好")
    await create_messages(c1.id, "assistant", "你好，有什么可以帮你？")
    await create_messages(c1.id, "user", "帮我写一首关于秋天的诗")
    print(f"[3] 会话 {c1.id} 插入 3 条消息")

    # 4. 查询该用户所有会话
    convs = await get_user_all_conversation(user.id)
    print(f"[4] 用户 {user.id} 的会话数: {len(convs)}")
    for c in convs:
        print(f"    - id={c.id}, title={c.title}, update_at={c.update_at}")

    # 5. 查询第一个会话所有消息
    msgs = await get_conversation_all_messages(c1.id)
    print(f"[5] 会话 {c1.id} 的消息数: {len(msgs)}")
    for m in msgs:
        print(f"    - [{m.role}] {m.content}")

    # 6. 删除一个会话
    ok = await delete_conversation(c1.id)
    print(f"[6] 删除会话 {c1.id}: {'成功' if ok else '失败'}")

    # 7. 验证级联删除
    async with Session() as session:
        session.expire_all()
    remaining = await count_messages(c1.id)
    async with Session() as session:
        conv_still = await session.get(Conversations, c1.id)
        c2_still = await session.get(Conversations, c2.id)

    print(f"[7] 会话 {c1.id} 删除后：")
    print(f"    - 会话本身存在? {conv_still is not None}")
    print(f"    - 剩余消息数:    {remaining}")
    print(f"    - 会话二存在?    {c2_still is not None}")

    if remaining == 0 and conv_still is None and c2_still is not None:
        print("    级联删除成功，且不影响其它会话")
    else:
        print("    级联删除不符合预期")


    await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())