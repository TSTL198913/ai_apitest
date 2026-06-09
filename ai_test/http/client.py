"""
HTTP 客户端封装
基于 httpx（支持同步和异步，HTTP/1.1 和 HTTP/2）
"""
import time
import json
from typing import Optional
import httpx
from .models import HttpRequest, HttpResponse, HttpMethod


class HttpClient:
    """
    HTTP 请求执行器

    设计思路：
    - 使用 httpx 而不是 requests，支持异步和 HTTP/2
    - 所有请求/响应都经过 Pydantic 模型，不做裸 dict 传递
    - 自动计算耗时
    - 统一异常处理
    """

    def __init__(self, verify_ssl: bool = True, default_timeout: int = 30):
        self.verify_ssl = verify_ssl
        self.default_timeout = default_timeout

    def execute(self, request: HttpRequest) -> HttpResponse:
        """
        执行一个 HTTP 请求并返回标准化的响应对象
        """
        start_time = time.time()

        try:
            with httpx.Client(
                    verify=self.verify_ssl,
                    timeout=request.timeout or self.default_timeout,
                    follow_redirects=request.allow_redirects
            ) as client:
                # 构造请求参数
                request_kwargs = {
                    "method": request.method.value,
                    "url": request.url,
                    "headers": request.headers,
                    "params": request.params,
                }

                if request.json_body is not None:
                    request_kwargs["json"] = request.json_body
                elif request.form_body is not None:
                    request_kwargs["data"] = request.form_body

                # 发送请求
                raw_response = client.request(**request_kwargs)

                # 解析响应体
                try:
                    body = raw_response.json()
                except (json.JSONDecodeError, ValueError):
                    body = raw_response.text

                elapsed_ms = (time.time() - start_time) * 1000

                return HttpResponse(
                    status_code=raw_response.status_code,
                    headers=dict(raw_response.headers),
                    body=body,
                    raw_body=raw_response.text,
                    elapsed_ms=elapsed_ms,
                    request=request
                )

        except httpx.TimeoutException:
            elapsed_ms = (time.time() - start_time) * 1000
            # 超时也返回一个 HttpResponse，让断言引擎去处理
            return HttpResponse(
                status_code=0,
                headers={},
                body=None,
                raw_body="",
                elapsed_ms=elapsed_ms,
                request=request
            )
        except httpx.ConnectError as e:
            elapsed_ms = (time.time() - start_time) * 1000
            return HttpResponse(
                status_code=0,
                headers={},
                body={"error": f"连接失败: {str(e)}"},
                raw_body=str(e),
                elapsed_ms=elapsed_ms,
                request=request
            )
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            return HttpResponse(
                status_code=0,
                headers={},
                body={"error": f"请求异常: {str(e)}"},
                raw_body=str(e),
                elapsed_ms=elapsed_ms,
                request=request
            )