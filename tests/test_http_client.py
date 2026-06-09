"""
HTTP 客户端单元测试
使用 httpx 的 mock 功能，不发起真实网络请求
"""
import pytest
from unittest.mock import patch, MagicMock
import httpx
from ai_test.http.client import HttpClient
from ai_test.http.models import HttpRequest, HttpResponse, HttpMethod


class TestHttpClientInit:
    """测试客户端初始化"""

    def test_default_init(self):
        """默认初始化参数"""
        client = HttpClient()
        assert client.verify_ssl is True
        assert client.default_timeout == 30

    def test_custom_init(self):
        """自定义初始化参数"""
        client = HttpClient(verify_ssl=False, default_timeout=60)
        assert client.verify_ssl is False
        assert client.default_timeout == 60


class TestHttpClientExecute:
    """测试请求执行"""

    def setup_method(self):
        self.client = HttpClient()

    def test_successful_get_request(self):
        """成功的 GET 请求"""
        request = HttpRequest(
            method=HttpMethod.GET,
            url="https://api.example.com/users",
            headers={"Accept": "application/json"}
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            # 模拟成功响应
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.json.return_value = {"users": [{"id": 1, "name": "张三"}]}
            mock_response.text = '{"users": [{"id": 1, "name": "张三"}]}'
            mock_request.return_value = mock_response

            response = self.client.execute(request)

            assert response.status_code == 200
            assert response.body == {"users": [{"id": 1, "name": "张三"}]}
            assert response.elapsed_ms > 0

    def test_successful_post_request_with_json(self):
        """成功的 POST 请求带 JSON body"""
        request = HttpRequest(
            method=HttpMethod.POST,
            url="https://api.example.com/users",
            json_body={"name": "李四", "email": "lisi@test.com"}
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.headers = {"Location": "/users/2"}
            mock_response.json.return_value = {"id": 2, "name": "李四"}
            mock_response.text = '{"id": 2, "name": "李四"}'
            mock_request.return_value = mock_response

            response = self.client.execute(request)

            assert response.status_code == 201
            assert response.body["id"] == 2

    def test_form_body_request(self):
        """表单请求"""
        request = HttpRequest(
            method=HttpMethod.POST,
            url="https://api.example.com/login",
            form_body={"username": "admin", "password": "secret"}
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {}
            mock_response.json.return_value = {"token": "abc123"}
            mock_response.text = '{"token": "abc123"}'
            mock_request.return_value = mock_response

            response = self.client.execute(request)
            assert response.status_code == 200

    def test_non_json_response(self):
        """非 JSON 响应体"""
        request = HttpRequest(method=HttpMethod.GET, url="https://example.com/plain")

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {"Content-Type": "text/plain"}
            mock_response.json.side_effect = ValueError("Not JSON")
            mock_response.text = "Hello, World!"
            mock_request.return_value = mock_response

            response = self.client.execute(request)

            assert response.status_code == 200
            assert response.body == "Hello, World!"
            assert response.raw_body == "Hello, World!"

    def test_timeout_handling(self):
        """请求超时应该返回 status_code=0 的响应"""
        request = HttpRequest(
            method=HttpMethod.GET,
            url="https://slow-api.example.com",
            timeout=1
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.side_effect = httpx.TimeoutException("Request timeout")

            response = self.client.execute(request)

            assert response.status_code == 0
            assert response.body is None
            assert response.elapsed_ms > 0

    def test_connection_error_handling(self):
        """连接失败应该返回 status_code=0 的响应"""
        request = HttpRequest(method=HttpMethod.GET, url="https://nonexistent.example.com")

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.side_effect = httpx.ConnectError("Connection refused")

            response = self.client.execute(request)

            assert response.status_code == 0
            assert "连接失败" in str(response.body.get("error", ""))

    def test_generic_exception_handling(self):
        """未知异常应该被捕获并返回 status_code=0"""
        request = HttpRequest(method=HttpMethod.GET, url="https://example.com")

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.side_effect = Exception("Something unexpected")

            response = self.client.execute(request)

            assert response.status_code == 0
            assert "请求异常" in str(response.body.get("error", ""))

    def test_request_with_query_params(self):
        """带查询参数的请求"""
        request = HttpRequest(
            method=HttpMethod.GET,
            url="https://api.example.com/users",
            params={"page": "1", "limit": "10"}
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {}
            mock_response.json.return_value = []
            mock_response.text = "[]"
            mock_request.return_value = mock_response

            self.client.execute(request)

            # 验证 params 被传递
            call_kwargs = mock_request.call_args[1]
            assert call_kwargs["params"] == {"page": "1", "limit": "10"}

    def test_elapsed_time_is_measured(self):
        """耗时应该被正确测量"""
        request = HttpRequest(method=HttpMethod.GET, url="https://example.com")

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {}
            mock_response.json.return_value = {}
            mock_response.text = "{}"
            mock_request.return_value = mock_response

            response = self.client.execute(request)

            assert response.elapsed_ms >= 0
            assert isinstance(response.elapsed_ms, float)

    def test_request_object_in_response(self):
        """响应中的 request 反向引用应该正确"""
        request = HttpRequest(
            method=HttpMethod.GET,
            url="https://example.com",
            headers={"X-Trace": "123"}
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.headers = {}
            mock_response.json.return_value = {}
            mock_response.text = "{}"
            mock_request.return_value = mock_response

            response = self.client.execute(request)

            assert response.request is not None
            assert response.request.url == "https://example.com"
            assert response.request.headers["X-Trace"] == "123"