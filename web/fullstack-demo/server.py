from fastapi import FastAPI
from fastapi.responses import FileResponse # 新增：用于返回文件
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import time
import os # 新增：用于路径处理

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserInput(BaseModel):
    text: str

# === 新增功能：当访问根目录 / 时，直接把 index.html 文件发给浏览器 ===
@app.get("/")
async def read_root():
    # 确保 server.py 和 index.html 在同一个文件夹下
    return FileResponse("index.html")

@app.post("/chat")
async def chat_endpoint(user_input: UserInput):
    print(f"收到请求: {user_input.text}")
    time.sleep(1)
    return {"reply": f"来自电脑的回复：我收到了【{user_input.text}】"}