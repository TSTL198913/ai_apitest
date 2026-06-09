"""
测试用例的数据模型
这是框架和用户之间的"合约"
用户按这个结构写 YAML，框架保证正确解析和校验
"""
from pydantic import BaseModel, Field, field_validator,model_validator
from typing import Optional, Literal
from .validator import VariableName  # 跨文件引用，后面定义
from ..assertion.models import AssertionRule
from ..http.models import HttpMethod


class ExtractRule(BaseModel):
    """
    从响应中提取变量
    示例：{name: "token", target: "json_body", path: "$.data.token"}
    """
    name: str           # 变量名，之后用 {{token}} 引用
    target: Literal["json_body", "header", "status_code", "text_body"]
    path: str           # jsonpath 或 header name


class HttpStep(BaseModel):
    """
    一个 HTTP 请求步骤
    """
    name: str = Field(description="步骤名称，报告中使用")
    method: HttpMethod
    url: str = Field(description="支持 {{variable}} 模板变量")
    headers: dict[str, str] = {}
    params: dict[str, str] = {}
    json_body: Optional[dict] = None
    form_body: Optional[dict] = None
    timeout: int = 30
    extract: list[ExtractRule] = []      # 提取变量
    assertions: list[AssertionRule] = [] # 断言列表
    skip_if: Optional[str] = None        # 条件跳过，如 {{env}} == "prod"


class TestCase(BaseModel):
    """
    一个完整的测试用例
    可以包含多个步骤，步骤间通过 extract 传递数据
    """
    name: str = Field(description="用例名称")
    description: str = ""
    tags: list[str] = []
    variables: dict[str, str] = {}
    steps: list[HttpStep] = []

    @model_validator(mode='after')
    def steps_not_empty(self):
        if not self.steps:
            raise ValueError("用例必须至少包含一个步骤")
        return self


class TestSuiteModel(BaseModel):
    """
    测试套件：一组用例 + 全局配置
    """
    name: str
    description: str = ""
    config: dict = {}
    before_all: list[HttpStep] = []
    after_all: list[HttpStep] = []
    test_cases: list[TestCase] = []

    @model_validator(mode='after')
    def cases_not_empty(self):
        if not self.test_cases:
            raise ValueError("测试套件必须至少包含一个用例")
        return self