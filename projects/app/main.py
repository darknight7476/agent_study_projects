from fastapi import FastAPI

from app.api import chat
from app.api import conversations
from app.api import users

app = FastAPI(
    title="Agent Backend",
    description="Agent Chat API",
    version="1.0.0"
)

# 注册路由
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(users.router)


@app.get("/")
async def root():
    return {"message": "Agent Backend is running"}