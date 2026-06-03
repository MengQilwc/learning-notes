#!/usr/bin/env python3
"""
测试网络连接和 httpbin.org 服务
"""
import urllib.request
from urllib.error import URLError, HTTPError
import socket

def test_connection():
    """测试网络连接"""
    print("=" * 50)
    print("网络连接测试")
    print("=" * 50)
    
    # 测试1: 基本网络连接
    print("\n1. 测试基本网络连接...")
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=5)
        print("✅ 基本网络连接正常")
    except OSError:
        print("❌ 基本网络连接失败")
        return False
    
    # 测试2: DNS解析
    print("\n2. 测试DNS解析...")
    try:
        socket.gethostbyname("httpbin.org")
        print("✅ DNS解析正常")
    except socket.gaierror:
        print("❌ DNS解析失败")
        return False
    
    # 测试3: HTTP连接
    print("\n3. 测试HTTP连接...")
    test_urls = [
        ("https://httpbin.org/get", "httpbin.org (HTTPS)"),
        ("https://jsonplaceholder.typicode.com/posts/1", "jsonplaceholder (备用)"),
        ("https://api.github.com", "GitHub API (备用)"),
    ]
    
    for url, name in test_urls:
        print(f"\n   测试 {name}...")
        try:
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            with urllib.request.urlopen(req, timeout=10) as response:
                print(f"   ✅ {name} 连接成功，状态码: {response.status}")
                if response.status == 200:
                    return True
        except HTTPError as e:
            print(f"   ⚠️  {name} HTTP错误: {e.code}")
        except URLError as e:
            print(f"   ❌ {name} 连接失败: {e.reason}")
        except Exception as e:
            print(f"   ❌ {name} 发生错误: {e}")
    
    return False

if __name__ == "__main__":
    success = test_connection()
    if success:
        print("\n" + "=" * 50)
        print("✅ 网络连接测试通过！")
        print("=" * 50)
    else:
        print("\n" + "=" * 50)
        print("❌ 网络连接测试失败")
        print("建议：")
        print("1. 检查网络连接")
        print("2. 检查防火墙设置")
        print("3. 尝试使用VPN或代理")
        print("=" * 50)
