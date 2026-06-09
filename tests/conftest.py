"""
pytest 共享配置和 fixtures
"""
import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
from ai_test.http.models import HttpRequest, HttpResponse, HttpMethod


@pytest.fixture
def sample_response() -> HttpResponse:
    """一个标准的成功响应"""
    return HttpResponse(
        status_code=200,
        headers={"Content-Type": "application/json", "X-Request-Id": "abc123"},
        body={"data": {"name": "张三", "age": 30, "email": "test@example.com"}},
        raw_body='{"data": {"name": "张三", "age": 30, "email": "test@example.com"}}',
        elapsed_ms=150.0
    )


@pytest.fixture
def error_response() -> HttpResponse:
    """一个 500 错误响应"""
    return HttpResponse(
        status_code=500,
        headers={"Content-Type": "application/json"},
        body={"error": "Internal Server Error", "trace_id": "xyz789"},
        raw_body='{"error": "Internal Server Error"}',
        elapsed_ms=2300.0
    )


@pytest.fixture
def empty_response() -> HttpResponse:
    """一个空响应体的响应"""
    return HttpResponse(
        status_code=204,
        headers={},
        body=None,
        raw_body="",
        elapsed_ms=50.0
    )


@pytest.fixture
def sample_get_request() -> HttpRequest:
    """一个标准的 GET 请求"""
    return HttpRequest(
        method=HttpMethod.GET,
        url="https://api.example.com/users/1",
        headers={"Authorization": "Bearer test-token"},
        timeout=30
    )


@pytest.fixture
def sample_post_request() -> HttpRequest:
    """一个标准的 POST 请求"""
    return HttpRequest(
        method=HttpMethod.POST,
        url="https://api.example.com/users",
        headers={"Content-Type": "application/json"},
        json_body={"name": "张三", "email": "test@example.com"}
    )