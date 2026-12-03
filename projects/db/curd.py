from sqlalchemy.ext.asyncio import AsyncSession


async def async_add(record, async_session: AsyncSession):
    # begin是顶级事务同一个session只能绑定一个
    # 为了能够在一个session里同时处理增删改查
    # 使用begin_nested保存检查点的方式，单个操作仍然具有原子性
    async with async_session.begin_nested():
        async_session.add(record)
        # begin_nested只会在一开始创建的时候flush
        # 所以下一次操作才会暴露上一次的错误
        # 为了保证错误在内部暴露，在最后手动flush
        await async_session.flush()

