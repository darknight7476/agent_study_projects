"""
数据库连接管理
"""
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from collections.abc import AsyncGenerator
from dotenv import load_dotenv
import os

load_dotenv()

engine = create_async_engine(
    os.getenv('postgresql_url'),
    pool_size=5,
    max_overflow=10,
)

Session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSession() as session:
        yield session
