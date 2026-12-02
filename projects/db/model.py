from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped, relationship
from sqlalchemy import Text, String, DateTime, func, ForeignKey, BigInteger
from typing import Literal


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'user'
    # autoincrement控制后续主键自增
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    conversations: Mapped[list['Conversations']] = relationship(back_populates='user')


class Conversations(Base):
    __tablename__ = 'conversations'

    id: Mapped[int] = mapped_column(BigInteger,primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id', ondelete='CASCADE'),nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # ?
    update_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    user: Mapped['User'] = relationship(back_populates='conversations')
    # cascade 定义了父节点变化时子节点如何变化
    messages: Mapped[list['Messages']] = relationship(back_populates='conversation', cascade='all, delete-orphan')

class Messages(Base):
    __tablename__ = 'messages'

    id: Mapped[int] = mapped_column(BigInteger,primary_key=True, autoincrement=True)
    conversions_id: Mapped[int] = mapped_column(ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    conversation: Mapped['Conversations'] = relationship(back_populates='messages')

    # 创建复合索引优化查询速度
    __table_args__ = (
        Index(
            "ix_messages_conversation_created",     # 索引名字
            "conversation_id",                      # 第一列
            "created_at"                            # 第二列
        ),
    )
