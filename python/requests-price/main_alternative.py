"""
使用备用测试服务的版本
如果 httpbin.org 不可用，可以使用这个版本进行测试
"""
import mini_requests

print("===========================")
print("  测试 mini_requests 库 (备用服务)")
print("===========================")

# 使用备用测试服务
print("\n--- 开始测试 GET 请求 (使用备用服务) ---")
url = "https://jsonplaceholder.typicode.com/posts/1"
r = mini_requests.get(url)

if r and r.status_code == 200:
    print(f"请求的 URL: {r.url}")
    print(f"响应状态码: {r.status_code}")
    response_json = r.json()
    if response_json:
        print(f"响应数据 (前3个字段): {dict(list(response_json.items())[:3])}")
    print("✅ GET 请求成功！")
else:
    print(f"GET 请求失败，状态码: {r.status_code if r else 'N/A'}")

print("\n--- 开始测试 POST 请求 (使用备用服务) ---")
my_data = {
    "title": "mini-requests",
    "body": "测试POST请求",
    "userId": 1
}
post_url = "https://jsonplaceholder.typicode.com/posts"
r_post = mini_requests.post(post_url, data=my_data)

if r_post and r_post.status_code == 201:  # jsonplaceholder 返回 201 Created
    print(f"响应状态码: {r_post.status_code}")
    post_json = r_post.json()
    if post_json:
        print("我们发送的数据:")
        print(my_data)
        print("服务器返回的数据:")
        print(f"  ID: {post_json.get('id')}")
        print(f"  Title: {post_json.get('title')}")
        print(f"  Body: {post_json.get('body')}")
    print("✅ POST 请求成功！")
else:
    print(f"POST 请求失败，状态码: {r_post.status_code if r_post else 'N/A'}")

print("\n--- 测试完成 ---")
print("\n提示：如果 httpbin.org 返回 503 错误，")
print("这通常是服务暂时不可用，不是你的代码问题。")
print("可以使用备用服务（如 jsonplaceholder）进行测试。")
