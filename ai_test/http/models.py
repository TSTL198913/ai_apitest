"""
HTTP 请求/响应的 Pydantic 数据模型
设计原则：所有外部输入输出都经过 Schema 校验，不做裸 dict 传递
"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from enum import Enum


class HttpMethod(str, Enum):
    """限定 HTTP 方法，防止拼写错误"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class HttpRequest(BaseModel):
    """
    一次 HTTP 请求的完整定义
    所有字段都有明确类型，不传的用 None
    """
    method: HttpMethod
    url: str  # 可能包含模板变量，如 {{base_url}}/users/{{user_id}}
    headers: dict[str, str] = {}
    params: dict[str, Any] = {}          # query string 参数
    json_body: Optional[dict] = None     # JSON 请求体
    form_body: Optional[dict] = None     # 表单请求体
    timeout: int = 30                     # 超时时间（秒）
    allow_redirects: bool = True


class HttpResponse(BaseModel):
    """
    HTTP 响应，框架内部流转时永远用这个对象
    """
    status_code: int
    headers: dict[str, str]={}
    body: Any = None                  # 已解析的 JSON body，或纯文本
    raw_body: str = ""                # 原始响应文本
    elapsed_ms: float = 0.0           # 响应耗时（毫秒）
    request: Optional[Any] = None  # 反向引用，方便追踪

    # class Config:
    #     arbitrary_types_allowed = True
    model_config = {"arbitrary_types_allowed": True}

    @property
    def json(self) -> Any:
        """方便访问 JSON body"""
        return self.body

    @property
    def text(self) -> str:
        return self.raw_body