import os

from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, PrimaryKeyConstraint
from sqlalchemy import insert, select, update, delete, ForeignKey
from sqlalchemy.orm import declarative_base, Mapped, mapped_column, sessionmaker, relationship, Session
from dotenv import load_dotenv
load_dotenv()

# 建立连接
postgresql_engine = create_engine(os.getenv('postgresql_url'), echo=True)
metadata = MetaData()

# try:
#     with postgresql_engine.connect() as connection:
#         print("PostgreSQL 连接成功!")
# except Exception as e:
#     print(f"连接失败: {e}")

"""
# core
# 定义一个users表
users_table = Table(
    'users', metadata,
    Column('id', Integer, primary_key=True),
    Column('name', String(50), nullable=True),
    Column('email', String(100), unique=True),
)

# metadata.create_all() 会检查所有与此 metadata 关联的表，并在数据库中创建它们
metadata.create_all(postgresql_engine)

# 增删改查
stmt_add = insert(users_table).values(name='Alice', email='alice@example.com')
with postgresql_engine.connect() as conn:
    conn.execute(delete(users_table).where(users_table.c.email == "alice@example.com"))
    result = conn.execute(stmt_add)
    conn.commit() # Core API 需要手动提交事务
    print(f"插入成功，主键 ID: {result.inserted_primary_key}")

stmt_find = select(users_table)
stmt_where = select(users_table).where(users_table.c.name == 'Alice')
with postgresql_engine.connect() as conn:
    # 执行查询并获取所有结果
    results = conn.execute(stmt_find).fetchall()
    for row in results:
        print(f"ID: {row.id}, Name: {row.name}, Email: {row.email}")

    result = conn.execute(stmt_where).first()
    if result:
        print(f"查询到 Alice: {result}")

stmt_update = (
    update(users_table)
    .where(users_table.c.name == 'Alice')
    .values(email='alice_new@example.com')
)

with postgresql_engine.connect() as conn:
    conn.execute(stmt_update)
    conn.commit()
    print("Alice 的邮箱已更新。")

stmt_delete = delete(users_table).where(users_table.c.name == 'Alice')

with postgresql_engine.connect() as conn:
    conn.execute(stmt_delete)
    conn.commit()
    print("Alice 的记录已删除。")

"""
"""
# orm
# 创建基类
Base = declarative_base()


# 定义User模型类,继承Base
class User(Base):
    __tablename__ = 'users'  # 数据库表名

    # 使用Mapped和mapped_column进行类型注解
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True)

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}', email='{self.email}')>"


# 创建表
Base.metadata.create_all(postgresql_engine)

# 会话类创建
Session = sessionmaker(bind=postgresql_engine)

# 增删改查
# 创建Session实例
with Session() as session:
    # 创建User对象
    new_user = User(name= 'Bob',email='bob@example.com')

    # 添加对象到Session
    session.add(new_user)

    # 提交事务，将更改写入数据库
    session.commit()
    print(f"新用户已创建: {new_user}")

with Session() as session:
    # 查询所有用户
    all_users = session.query(User).all()
    print(f"所有用户: {all_users}")

    # 按条件查询
    bob = session.query(User).filter_by(name='Bob').first()
    print(f"查询到的 Bob: {bob}")

    stmt = select(User).where(User.name == 'Bob')
    bob = session.execute(stmt).scalar_one_or_none()
    print(f"2.0 风格查询到的 Bob: {bob}")

with Session() as session:
    user_update = session.query(User).filter_by(name= 'Bob').first()
    if user_update:
        user_update.email = 'bob_new@example.com'
        session.commit()
        print("Bob 的邮箱已更新。")

with Session() as session:
    user_delete = session.query(User).filter_by(name= 'Bob').first()
    if user_delete:
        session.delete(user_delete)
        session.commit()
        print("Bob 的记录已删除。")
"""

Base = declarative_base()
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    # 'addresses' 属性将关联到 Address 对象列表
    # back_populates 用于建立双向关系
    addresses: Mapped[list['Address']] = relationship(back_populates='user')

class Address(Base):
    __tablename__ = 'addresses'
    id: Mapped[int] = mapped_column(primary_key=True)
    email_address: Mapped[str] = mapped_column(String(100))
    # ForeignKey 指明了外键约束
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    # 'user' 属性将关联到单个 User 对象
    user: Mapped["User"] = relationship(back_populates='addresses')

Base.metadata.create_all(postgresql_engine)
with Session(postgresql_engine) as session:
    # 创建用户和地址
    user = User(name='David')
    address1 = Address(email_address='david@home.com', user=user)
    address2 = Address(email_address='david@work.com', user=user)

    session.add_all([user, address1, address2])
    session.commit()

    # 通过关系访问数据
    retrieved_user = session.query(User).filter_by(name='David').one()
    print(f"用户 {retrieved_user.name} 的地址: {[addr.email_address for addr in retrieved_user.addresses]}")
