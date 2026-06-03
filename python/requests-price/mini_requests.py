import json
import urllib.request
from urllib.error import HTTPError


class Response:
    """
    一个简单的 Response 对象，用来模仿 requests.Response
    """

    def __init__(self, url, status_code, content):
        self.url = url
        self.status_code = status_code  # 响应状态码，如 200, 404
        self.content = content  # 原始的字节(bytes)响应体

    @property
    def text(self):
        """
        将字节响应体解码为字符串
        """
        try:
            return self.content.decode('utf-8')
        except (UnicodeDecodeError, TypeError):
            # 处理非文本内容（如图片）或 None
            return ""

    def json(self):
        """
        将字符串解析为 JSON 字典
        """
        try:
            return json.loads(self.text)
        except json.JSONDecodeError:
            print("解析 JSON 失败")
            return None

    def __repr__(self):
        # 这是一个辅助方法，方便我们打印 Response 对象
        return f"<Response [{self.status_code}]>"


def get(url):
    """
    发送一个 GET 请求
    """
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            status_code = response.status
            content = response.read()
            return Response(url, status_code, content)

    except HTTPError as e:
        return Response(e.url, e.code, e.read())

    except Exception as e:
        print(f"GET 请求发生未知错误: {e}")
        return Response(url, 500, b"")  # 返回一个空错误响应


def post(url, data=None):
    """
    发送一个 POST 请求 (只支持 JSON 数据)
    """
    headers = {
        'Content-Type': 'application/json'
    }

    if data:
        payload = json.dumps(data).encode('utf-8')
    else:
        payload = None

    req = urllib.request.Request(url, data=payload, headers=headers, method='POST')

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            status_code = response.status
            content = response.read()
            return Response(url, status_code, content)

    except HTTPError as e:
        return Response(e.url, e.code, e.read())

    except Exception as e:
        print(f"POST 请求发生未知错误: {e}")
        return Response(url, 500, b"")