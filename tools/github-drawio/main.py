# main.py
import os
import socket

# 获取容器的主机名（在Docker里，主机名通常就是容器ID的一部分）
container_id = socket.gethostname()

print("\n" + "="*40)
print("🎉  Hello World! 你好，世界！")
print("🚀  恭喜你，成功构建并运行了你的第一个 Docker 容器！")
print(f"📦  我是从这个容器里发出的声音 (容器ID): {container_id}")
print("="*40 + "\n")