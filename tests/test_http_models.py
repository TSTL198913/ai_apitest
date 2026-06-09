"""
HTTP 请求/响应模型的单元测试
验证 Pydantic 模型的序列化、反序列化、类型校验、边界条件
"""
import pytest
from pydantic import ValidationError
from ai_test.http.models import HttpRequest, HttpResponse, HttpMethod


class TestHttpMethod:
    """测试 HTTP 方法枚举"""

    def test_valid_methods(self):
        """所有标准 HTTP 方法都应该能正常创建"""
        assert HttpMethod.GET == "GET"
        assert HttpMethod.POST == "POST"
        assert HttpMethod.PUT == "PUT"
        assert HttpMethod.DELETE == "DELETE"
        assert HttpMethod.PATCH == "PATCH"
        assert HttpMethod.HEAD == "HEAD"
        assert HttpMethod.OPTIONS == "OPTIONS"

    def test_invalid_method_raises_error(self):
        """非法 HTTP 方法应该抛出 ValidationError"""
        with pytest.raises(ValidationError):
            HttpRequest(method="INVALID", url="https://example.com")


class TestHttpRequest:
    """测试 HTTP 请求模型"""

    def test_minimal_request(self):
        """最小合法请求：只需要 method 和 url"""
        req = HttpRequest(method=HttpMethod.GET, url="https://example.com")
        assert req.method == HttpMethod.GET
        assert req.url == "https://example.com"
        assert req.headers == {}
        assert req.params == {}
        assert req.json_body is None
        assert req.form_body is None
        assert req.timeout == 30
        assert req.allow_redirects is True

    def test_full_request(self, sample_post_request):
        """完整请求的所有字段都应该正确"""
        req = sample_post_request
        assert req.method == HttpMethod.POST
        assert req.json_body == {"name": "张三", "email": "test@example.com"}

    def test_request_serialization(self, sample_get_request):
        """请求模型应该能正确序列化为 dict"""
        d = sample_get_request.model_dump()
        assert d["method"] == "GET"
        assert d["url"] == "https://api.example.com/users/1"
        assert isinstance(d["headers"], dict)

    def test_request_deserialization(self):
        """从 dict 反序列化应该得到正确的模型"""
        data = {
            "method": "DELETE",
            "url": "https://example.com/resource/1",
            "headers": {"X-Custom": "value"},
            "timeout": 60
        }
        req = HttpRequest(**data)
        assert req.method == HttpMethod.DELETE
        assert req.timeout == 60

    def test_form_body_mutually_exclusive_with_json(self):
        """form_body 和 json_body 可以同时存在（由业务层决定优先级）"""
        req = HttpRequest(
            method=HttpMethod.POST,
            url="https://example.com",
            json_body={"key": "json"},
            form_body={"key": "form"}
        )
        assert req.json_body is not None
        assert req.form_body is not None

    def test_missing_url_raises_error(self):
        """缺少必填字段 url 应该报错"""
        with pytest.raises(ValidationError):
            HttpRequest(method=HttpMethod.GET)

    def test_missing_method_raises_error(self):
        """缺少必填字段 method 应该报错"""
        with pytest.raises(ValidationError):
            HttpRequest(url="https://example.com")


class TestHttpResponse:
    """测试 HTTP 响应模型"""

    def test_minimal_response(self):
        """最小合法响应"""
        resp = HttpResponse(status_code=200)
        assert resp.status_code == 200
        assert resp.headers == {}
        assert resp.body is None
        assert resp.raw_body == ""
        assert resp.elapsed_ms == 0.0

    def test_response_json_property(self, sample_response):
        """json 属性应该返回 body"""
        assert sample_response.json == sample_response.body

    def test_response_text_property(self, sample_response):
        """text 属性应该返回 raw_body"""
        assert sample_response.text == sample_response.raw_body

    def test_response_serialization(self, sample_response):
        """响应模型应该能正确序列化"""
        d = sample_response.model_dump()
        assert d["status_code"] == 200
        assert d["elapsed_ms"] == 150.0

    def test_large_body_handling(self):
        """大响应体应该能正常处理"""
        large_data = {"items": [{"id": i, "name": f"item_{i}"} for i in range(1000)]}
        resp = HttpResponse(status_code=200, body=large_data)
        assert len(resp.body["items"]) == 1000

    def test_none_body(self):
        """body 为 None 应该正常"""
        resp = HttpResponse(status_code=204, body=None)
        assert resp.json is None
        assert resp.text == ""

    def test_non_json_body(self):
        """非 JSON 响应体"""
        resp = HttpResponse(status_code=200, body="plain text", raw_body="plain text")
        assert resp.json == "plain text"


class TestHttpRequestEdgeCases:
    """边界场景测试"""

    def test_url_with_template_variables(self):
        """URL 可以包含模板变量"""
        req = HttpRequest(method=HttpMethod.GET, url="{{base_url}}/users/{{user_id}}")
        assert "{{base_url}}" in req.url
        assert "{{user_id}}" in req.url

    def test_empty_headers(self):
        """空 headers 使用默认值"""
        req = HttpRequest(method=HttpMethod.GET, url="https://example.com")
        assert req.headers == {}

    def test_complex_nested_body(self):
        """复杂嵌套 JSON body"""
        complex_body = {
            "user": {
                "name": "张三",
                "roles": ["admin", "editor"],
                "metadata": {"department": "engineering", "level": 5}
            }
        }
        req = HttpRequest(
            method=HttpMethod.POST,
            url="https://example.com",
            json_body=complex_body
        )
        assert req.json_body["user"]["roles"][0] == "admin"
        assert req.json_body["user"]["metadata"]["level"] == 5