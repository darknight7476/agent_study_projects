from app.db.model import Base, User, Conversations, Messages
from app.db.db_curd import *
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings
from datetime import datetime, timezone
import asyncio


engine = create_async_engine(settings.DATABASE_URL)

# expire_on_commit=False 防止 commit 后对象属性过期，导致后续访问触发额外的IO
Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def main():
    await init_db(engine)
    async with Session() as db:
    # 1. 创建用户
        user = await create_user(db,"alice", "alice@example.com")
        print(f"[1] 创建用户: id={user.id}, name={user.user_name}")

        # 2. 创建两个会话
        c1 = await create_conversation(db,user.id, "会话一")
        c2 = await create_conversation(db,user.id, "会话二")
        print(f"[2] 创建会话: c1.id={c1.id}, c2.id={c2.id}")

        # 3. 第一个会话插入 3 条消息
        await create_messages(db,c1.id, "user", "你好")
        await create_messages(db,c1.id, "assistant", "你好，有什么可以帮你？")
        await create_messages(db,c1.id, "user", "帮我写一首关于秋天的诗")
        print(f"[3] 会话 {c1.id} 插入 3 条消息")

        # 4. 查询该用户所有会话
        convs = await get_user_all_conversation(db,user.id)
        print(f"[4] 用户 {user.id} 的会话数: {len(convs)}")
        for c in convs:
            print(f"    - id={c.id}, title={c.title}, update_at={c.update_at}")

    # 5. 查询第一个会话所有消息
    # msgs = await get_conversation_all_messages(c1.id)
    # print(f"[5] 会话 {c1.id} 的消息数: {len(msgs)}")
    # for m in msgs:
    #     print(f"    - [{m.role}] {m.content}")

    async with Session() as session:
        try:
            print(f"[5] 会话 {c1.id}:")
            result = await get_conversation_messages(session, conversation_id=c1.id, user_id=231)
            for messages in result:
                print(f'role:{messages.role}\ncontent:{messages.content}')
        except Exception as e:
            print(str(e))

    # 6. 删除一个会话
    async with Session() as session:
        ok = await delete_conversation(db,c1.id)
        print(f"[6] 删除会话 {c1.id}: {'成功' if ok else '失败'}")

    # 7. 验证级联删除
    async with Session() as session:
        session.expire_all()
        remaining = await count_messages(session,c1.id)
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