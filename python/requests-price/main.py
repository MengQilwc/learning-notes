import mini_requests  # 导入我们自己写的库！

print("===========================")
print("  测试 mini_requests 库")
print("===========================")

print("\n--- 开始测试 GET 请求 ---")
url = "https://httpbin.org/get"
r = mini_requests.get(url)

if r and r.status_code == 200:
    print(f"请求的 URL: {r.url}")
    print(f"响应状态码: {r.status_code}")
    response_json = r.json()
    print(f"JSON['url']: {response_json['url']}")
    print("✅ GET 请求成功！")
else:
    print(f"GET 请求失败，状态码: {r.status_code if r else 'N/A'}")

print("\n--- 开始测试 404 错误 ---")
url_404 = "https://httpbin.org/status/404"
r_404 = mini_requests.get(url_404)

if r_404:
    print(f"请求的 URL: {r_404.url}")
    print(f"响应状态码: {r_404.status_code}")
    if r_404.status_code == 404:
        print("✅ 成功捕获 404 状态！")

print("\n--- 开始测试 POST 请求 ---")
my_data = {
    "name": "mini-requests",
    "version": 1.0,
    "user": "coder"
}
post_url = "https://httpbin.org/post"
r_post = mini_requests.post(post_url, data=my_data)

if r_post and r_post.status_code == 200:
    print(f"响应状态码: {r_post.status_code}")
    post_json = r_post.json()
    print("我们发送的数据:")
    print(my_data)
    print("服务器收到的数据:")
    print(post_json['json'])

    assert my_data == post_json['json']
    print("✅ POST 数据验证成功！")
else:
    print(f"POST 请求失败，状态码: {r_post.status_code if r_post else 'N/A'}")