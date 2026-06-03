# --- 这就是菜谱 ---

# 1. 选底座：我们不需要从零开发操作系统，直接用官方最小版的 Python 环境
FROM python:3.9-slim

# 2. 设厨房：在容器内部创建一个工作目录叫 /app
WORKDIR /app

# 3. 搬食材：把这台电脑当前目录下的 main.py 文件，复制到容器里的 /app 目录下
COPY main.py .

# 4. 开火：告诉容器，一旦启动，就执行 python main.py 这个命令
CMD ["python", "main.py"]