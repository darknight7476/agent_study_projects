# 本周理论知识

## [同步与异步](../week01/concepts.md)

同步任务是阻塞式顺序串行完成，异步任务会并发等待完成任务消耗时间只取决于最长的任务

| 对比维度       | 同步             | 异步                 |
| -------------- | ---------------- | -------------------- |
| 执行方式       | 按顺序执行       | 任务交替推进         |
| 等待期间       | 通常阻塞当前线程 | 可以执行其他任务     |
| 代码复杂度     | 较低             | 相对较高             |
| I/O 密集型任务 | 效率可能较低     | 通常效率较高         |
| CPU 密集型任务 | 适合直接执行     | 单纯异步不一定有优势 |

## 协程

可以暂停执行并在之后恢复执行的函数

在python中涉及协程的基础库是`asyncio`大多异步框架都基于此进行搭建，使用`async`和`await`标识异步函数，真正允许不能直接调用`main()`，`asyncio`提供了几种方法

```python
# 运行最外层入口函数
asyncio.run() 

# 对协程执行 await
async def main():
    await say_after(1, 'hello')
    await say_after(2, 'world')

# asyncio.create_task()用来并发运行多个协程
async def main():
    task1 = asyncio.create_task(
        say_after(1, 'hello'))
    task2 = asyncio.create_task(
        say_after(2, 'world'))
    await task1
    await task2

# 使用asyncio.TaskGroup类替换
async def main():
    async with asyncio.TaskGroup() as tg:
        task1 = tg.create_task(
            say_after(1, 'hello'))
        task2 = tg.create_task(
            say_after(2, 'world'))
```

能够使用`await`的三类可等待对象

1. 协程
2. 任务
3. Future

>协程包括协程函数(定义为async def的函数)和协程对象(调用协程函数返回的对象)
>
>任务是由 `asyncio.create_task() `等函数封装的协程，能够自动并发调度协程
>
>Future表示一个异步操作的结果

## 创建任务

`asyncio.create_task(coro, ***, name=None, context=None)`函数被用来将协程封装为Task并调度执行

`asyncio.TaskGroup.create_task()` 可允许方便地等待包含多个相关任务的分组

```python
async with asyncio.TaskGroup() as tg:
        task1 = tg.create_task(some_coro(...))
        task2 = tg.create_task(another_coro(...))
    print("Both tasks have completed now.")
```

>`async with` 语句将等待分组中的所有任务结束。在等待期间，仍可将新任务添加到分组中,一旦最后的任务完成并退出 `async with` 代码块，将无法再向分组添加新任务
>
>保存一个指向此函数的结果的引用，以避免任务在执行过程中消失。事件循环将只保留对任务的弱引用，未在其他地方被引用的任务可能在任何时候被作为垃圾回收

`asyncio.gather(*aws, return_exceptions=False)`可以并发运行aws序列中的可等待对象，如果所有可等待对象都成功完成，结果将是一个由所有返回值聚合而成的列表。结果值的顺序与aws 中可等待对象的顺序一致可以被`Task.Group`取代，出现异常不会直接取消全部任务

`coroutine asyncio.to_thread(func, /, **args, ***kwargs)`在不同的线程中异步地运行函数 *func*，避免在协程中阻塞事件循环

> 协程和Task的区别	
>
> 协程的特点：
>
> - 是惰性的，创建后不会自动执行
> - 需要被 `await`，或者被包装成 `Task` 才会运行
>
> `Task` 是 asyncio 中的调度单位其特点为：
>
> - 包装协程
> - 可被事件循环调度(在创建完的那一刻就已经在事件循环中开始执行了)
> - 可以并发运行
> - 可以 `await`(这里await作用不再是启动，而是为了等待结束并获取结果)
>
> > 协程是“要做的事情”，Task 是“已经交给事件循环去安排执行的事情”

`asyncio.wait_for(aw, timeout)`等待aw完成，timeout秒后超时，aw是协程会自动执行,注意超时后会等待aw协程真正被取消

`asyncio.wait(aws, *, timeout=None, return_when=ALL_COMPLETED)`并发地运行*可迭代对象aws中的实例*并进入阻塞状态直到满足 *return_when* 所指定的条件：`FIRST_COMPLETED`、`FIRST_EXCEPTION`、`ALL_COMPLETED`

`asyncio.as_completed(aws, *, timeout=None)`(产生任务的生成器不可被用作 aws 可迭代对象)返回一个产生协程的迭代器，谁先完成就先处理谁。

## 事件循环

它负责：

1. 管理多个协程任务
2. 调度协程开始执行
3. 检查哪些任务正在等待
4. 当等待条件满足时，恢复相应任务
5. 不断循环，直到任务完成

| 结构                      | 作用                                             |
| :------------------------ | :----------------------------------------------- |
| **就绪队列 ready queue**  | 存放“现在就可以执行”的回调（callback）           |
| **定时器堆 timer heap**   | 存放 `call_later` / `sleep` 这类定时任务         |
| **I/O 多路复用 selector** | 监听 socket 等 I/O 事件（epoll / kqueue / IOCP） |

```python
while True:
    # 1. 计算最近的定时器还有多久到期，作为 select 的超时时间
    timeout = 计算到下一个定时器的剩余时间()

    # 2. 等待 I/O 事件，最多等 timeout
    events = selector.select(timeout)

    # 3. 把到期的定时器回调、I/O 回调放进就绪队列
    把到期的定时器回调加入 ready
    把就绪的 I/O 回调加入 ready

    # 4. 依次执行就绪队列里的所有回调
    for callback in ready:
        callback()
```

本身协程的执行还是由Task内部进行完成，示例如下：

```text
asyncio.run(main())
  └─ 创建事件循环，把 main 协程包装成 Task，放入就绪队列

事件循环 run_forever()
  └─ 从 ready 取出 main 的 Task.__step
       └─ main_coro.send(None)
            ├─ create_task(A)  → A 的 Task.__step 加入 ready
            ├─ create_task(B)  → B 的 Task.__step 加入 ready
            ├─ print("任务已经创建")
            └─ await task1  → main 挂起，等 task1 完成

事件循环继续
  └─ 取出 A 的 Task.__step → A_coro.send(None) → 执行到 sleep(2)，注册定时器，挂起
  └─ 取出 B 的 Task.__step → B_coro.send(None) → 执行到 sleep(1)，注册定时器，挂起
  └─ 就绪队列空了，selector.select(超时=1s)

1 秒后
  └─ B 的定时器到期 → 把 B 的 __wakeup 放入 ready
  └─ 取出 B 的 __wakeup → B_coro.send(None) → 打印 "B: 完成" → 协程结束 → task2 设置结果
       └─ task2 完成 → 触发 main 上挂的 await task2 的回调（但 main 还在等 task1）

2 秒后
  └─ A 的定时器到期 → 把 A 的 __wakeup 放入 ready
  └─ 取出 A 的 __wakeup → A_coro.send(None) → 打印 "A: 完成" → 协程结束 → task1 设置结果
       └─ task1 完成 → main 被唤醒，加入 ready

事件循环取出 main 的 __wakeup
  └─ main_coro.send(None) → await task1 返回 → 执行 await task2（已完成，立即返回）→ main 结束
```

## 同步原语

`asyncio.Lock`实现互斥锁的类保证对共享资源的独占

- **acquire**()：获取锁。一个以上的协程在等待锁，被执行的协程将是第一个开始等待锁的协程

- **release**()

  释放锁。当锁为 *locked* 时，将其设为 *unlocked* 并返回

- **locked**()

  如果锁为 *locked* 则返回 `True`

```python
lock = asyncio.Lock()

# ... later
async with lock:
    # access shared state
```

`asyncio.Semaphore` 管理一个内部计数器，每次 `acquire()` 减一，`release()` 加一，计数器为 0 时后续 `acquire()` 会阻塞等待。

解决的是“**同时最多跑 N 个**”的问题，而不是“每秒最多跑 N 个”

```python
semaphore = asyncio.Semaphore(3)

async with semaphore:
    print(f"用户 {user_id} 开始请求")
```

## SQLAlchemy(ORM)

直接使用数据库需要编写大量的SQL语句，这是极其不健康的，为了简化这个过程同时屏蔽不同数据库之间的差异，ORM采用抽象对象的方式代替数据库原生SQL操作

中间存在以下映射：

1. 数据库表--->python类
2. 数据库记录--->python对象
3. 数据库字段--->python对象属性

```python
# 将表映射为一个类
class User(Base):
    # 表的名称
    __tablename__ = "user_account"
	# 声明表的列
    # 名称对应数据库中列名
    # 每列的数据类型由Mapped[]注释的类型决定
    # 每个表都需要有一个主键，在类中体现为必须有个设置为primary_key=True的属性
    id: Mapped[int] = mapped_column(primary_key=True)
    # mapped_column可以自定义更细致的列的属性
    name: Mapped[str] = mapped_column(String(30))
    fullname: Mapped[Optional[str]]
	# relationship表示两个表之间的关联关系
    addresses: Mapped[List["Address"]] = relationship(
         back_populates="user", cascade="all, delete-orphan"
     )
```

### Core API

#### 建立连接

首先需要构建数据库连接字符串，利用`create_engine`构建连接后才能进行后续操作(其本身只是一个管理者，重复创建没有收益)

```python
'''
dialect+driver://username:password@host:port/database 
dialect: 数据库类型，如 mysql, postgresql
driver: 使用的驱动，如 pymysql, psycopg2
username/password: 数据库的用户名和密码
host/port: 数据库服务器地址和端口
database: 要连接的数据库名称
'''
postgresql_url = "postgresql+psycopg2://user:password@localhost:5432/mydatabase"
postgresql_engine = create_engine(postgresql_url, echo=True)
```

在创建`engine`时还会创建数据库连接池，最好一个模块创建一个全局连接，多次重复创建会出现污染连接池、连接泄露等问题

> 数据库连接池：**预先创建并维护一组数据库连接，应用需要时从池中借用，用完归还，从而避免频繁创建和销毁连接，并控制数据库连接数量**，基本流程如下
>
> ```python
> 应用请求数据库
>   -> 从连接池借一个连接
>   -> 执行 SQL / ORM 操作
>   -> 提交或回滚事务
>   -> 连接归还连接池
> ```

#### 定义表

数据库中的表可以通过`Table`对象描述

```python
# 建立连接
postgresql_url = 'postgresql+psycopg2://postgres:postgre123@localhost:5432/mydb'
postgresql_engine = create_engine(postgresql_url, echo=True)
metadata = MetaData()

# 定义一个users表
users_table = Table(
    'users', metadata,
    Column('id', Integer, primary_key=True),
    Column('name', String(50), nullable=True),
    Column('email', String(100), unique=True),
)

# metadata.create_all() 会检查所有与此 metadata 关联的表，并在数据库中创建它们
metadata.create_all(postgresql_engine)
```

#### 增删改查

```python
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
```

### ORM API

ORM与Core不同是将数据库表映射为类，能够以面向对象的方法去处理数据库

#### 声明模型

常见方式利用超类`declarative_base`创建一个基类，所有的ORM都是从该基类派生的子类，具体的映射方法都被写好在基类当中，在子类中只需要定义列即可

```python
# 创建基类
Base = declarative_base()
# 目前更推荐这种方式
class Base(DeclarativeBase):
    pass

# 定义User模型类,继承Base
class User(Base):
    # 指定该类映射到哪张表
    __tablename__ = 'users'  # 数据库表名

    # 使用Mapped和mapped_column进行类型注解
    # Mapped主要用于类型检查
    # mapped_column定义数据库层面列的属性
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True)

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}', email='{self.email}')>"

# 创建表
Base.metadata.create_all(postgresql_engine)
```

声明式基类主要用来告诉SQLAlchemy哪些类是数据库表类，主要完成：

1. **收集映射信息**：读取类中定义的 `__tablename__`、`mapped_column` 等属性
2. **构建 `Table` 对象**：在底层的 `MetaData` 集合中，为 `User` 类创建对应的数据库表结构定义
3. **注册映射器**：将该类与数据库表之间的转换逻辑（Mapper）注册到 SQLAlchemy 的 `registry` 中

> ​	其它类全都继承Base类，所以`Base.metadata`保存了子类所有关于数据库表结构定义的元数据，所以可以只对Base进行`create_all`操作即可创建所有不存在的表，如果是对已知表进行结构变更等操作需要使用`Alembic`迁移
>
> ​	必须要先定义模型再建表，不然Base的元数据中不会注册子类

#### Session

ORM中的工作区，所有增删改查都要现在Sesison中记录在统一commit，用于管理ORM对象以及事务

> 一个session只能支持一个begin顶级事务块的绑定如果同时存在多个begin的创建，那么第二个开始就会抛出错误，可以使用begin_nested创建保存点来在内部替换，但是begin_nested只会在创建的时候进行flush，需要内部手动flush不然错误会传到下一个操作导致操作原子性受到影响

> session中主要是add、flush、commit，整个流程如下所示：
>
> ```python
> transient（游离，未关联 Session）
>    │ add() / add_all()
>    ▼
> pending（已登记，尚无主键，未发 SQL）
>    │ flush()（自动或手动）
>    ▼
> persistent（已写入当前事务，有主键，可被查询命中）
>    │ commit()
>    ▼
> （提交后默认 expire，对象属性过期；Session 关闭后变 detached）
> ```
>
> 需要注意的是`add`并没有写入库，同时同一对象重复插入是不行的，add一个对象会触发级联连带着关联对象一起添加，此时还没写入库无主键
>
> flush会把前面的更改全都同步到数据库当前session中,此时还没有完成持久化，其它会话还读不到，同时注意query和execute之前会自动flush一次
>
> commit=flush+数据库commit，但是执行过后所有对象都会被标为过期，想要访问之前的对象需要重新发送

> update
>
> ```python
> session.get() → 对象进入 identity map（被 Session 跟踪）
>        │
> obj.attr = x → 属性 setter 被拦截，对象标记 dirty，记入 attribute history
>        │        （仅改内存，无 SQL）
>        ▼
> flush() → Unit of Work 比对 history，只对变化的列发 UPDATE（在事务内）
>        │
> commit() → 结束事务，改动持久化、对其他会话可见
> ```
>
> SQLAlchemy维护`session.new`（pending）、`session.dirty`（已跟踪且被改）、`session.deleted`三类集合
>
> attribute history以`(added, unchanged, deleted)`形式记录修改，每次只会改变被修改的列
>
> 如果修改完后不commit，事务结束后修改也会丢失

> delete是反方向的add
>
> ```text
> session.delete(obj) → 对象标记 deleted，加入 session.deleted（仅内存，无 SQL）
>        │
> flush() → 发 DELETE 语句（在当前事务内），对象从 identity map 移除
>        │
> commit() → 事务提交，删除对其他会话可见，对象变 detached
>    （若 rollback → DELETE 被撤销，对象恢复 persistent）
> ```
>
> 同时delete智能不能针对刚add还未flush的对象，不会级联删除，同时delete后对象属性仍可访问

```python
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
	
    # 推荐做法
    stmt = select(User).where(User.name == 'Bob')
    bob = session.execute(stmt).scalar_one_or_none()
    print(f"2.0 风格查询到的 Bob: {bob}")

with Session() as session:
    #get
    # 根据主键查询对象
	user_update = session.get(User, 1)
    # query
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
```

session最好通过`with`上下文管理器使用保证会话在结束后被正确关闭

sessionmarker只是一个可以批量生成相同配置session的一个工厂，因为每次操作都应该使用独立的session避免相互影响，所以为了避免重复创建操作设计了这样的方式进行配置复用

> execute返回Result，scalars返回ORM对象

#### 数据库迁移

数据库表结构发生变化需要更新，手动更新容易出错，为此可使用`Alembic`自动检测变化并生成迁移脚本

#### 关系定义

ORM还可以处理表之间的关系

> 注意区分
>
> | ForeignKey     | 外键，建立数据库层面的关联      |
> | -------------- | ------------------------------- |
> | relationship   | 建立 Python 对象之间的关联      |
> | back_populates | 在两个 ORM 属性之间建立双向关系 |

```python
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'user'
    id: Mapped[int] = mapped_column(primary_key=True)
    chats: Mapped[list['ChatHistory']] = relationship(
        back_populates='user'
    )

class ChatHistory(Base):
    __tablename__ = 'chathistory'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'))
    session_id: Mapped[int] = mapped_column(nullable=False)
    role: Mapped[Literal['user', 'system', 'assistant']] = mapped_column(String(20),nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    user: Mapped['User'] = relationship(
        back_populates='chats'
    )
```

```text
users (一)                          chat_history (多)
┌──────────┐                       ┌──────────────────────┐
│ id (PK)  │◄──────────────────────│ user_id (FK → users.id)│
└──────────┘   物理外键在"多"方     │ id (PK)               │
                                    │ content               │
                                    └──────────────────────┘

ORM 层：
User.chats        → Mapped[list[ChatHistory]]  （集合侧，一对多）
ChatHistory.user  → Mapped["User"]             （标量侧，多对一）
两者通过 back_populates 配对成同一个关系的两端
```

关系型数据库要求**"多"的一方必须持有指向"一"的一方的主键**，所以外键必须写在`ChatHistory`

Mapped不同推断出的关系方向以及类型就不同

back_populates能够自动实现内存同步

## 异步ORM

异步engine需要使用`create_async_engine`

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,        # 池里常驻连接数
    max_overflow=20,     # 高峰期最多再临时建 20 个（超出就排队）
    pool_timeout=30,     # 借不到连接最多等 30s，超时抛 TimeoutError
    pool_recycle=1800,   # 连接用满 30 分钟强制回收重建（防止服务端/防火墙悄悄断开）
    pool_pre_ping=True,  # 借出前先 SELECT 1 探活，死了自动换新的
)
```

## 依赖注入

使用依赖的方式将重复执行的代码采用更简洁的形式加入函数执行中，使用逻辑同`Body`,但是传入的对象是类似函数的可调用对象（不止函数，类也可以），不需要加()

> 使用类时，fastapi会自动获取参数进行创建类
>
> 同时支持任意深度的嵌套定义的可调用对象

```python
from typing import Annotated
from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```

当然不是所有的依赖都是路径操作函数需要的，装饰器	和应用同样可以设置依赖项

```python
async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])

# dependencies参数控制
@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```

