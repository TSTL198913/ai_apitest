"""
断言系统的数据模型
设计原则：每种断言类型是一个独立的类，失败信息包含足够上下文
"""
from pydantic import BaseModel, Field
from typing import Optional, Any, Literal
from enum import Enum


class AssertionOperator(str, Enum):
    """断言比较运算符"""
    EQ = "eq"  # 等于
    NE = "ne"  # 不等于
    GT = "gt"  # 大于
    LT = "lt"  # 小于
    GTE = "gte"  # 大于等于
    LTE = "lte"  # 小于等于
    CONTAINS = "contains"  # 包含
    MATCHES = "matches"  # 正则匹配
    EXISTS = "exists"  # 存在（jsonpath 取值不为 None）
    NOT_EXISTS = "not_exists"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"


class AssertionTarget(str, Enum):
    """断言检查的目标位置"""
    STATUS_CODE = "status_code"
    JSON_BODY = "json_body"  # 用 jsonpath 取值
    HEADER = "header"
    RESPONSE_TIME = "response_time"  # 响应时间（毫秒）
    TEXT_BODY = "text_body"


class AssertionRule(BaseModel):
    """
    一条断言规则的定义

    示例：
    - 检查状态码：target=status_code, operator=eq, expected=200
    - 检查返回字段：target=json_body, path="$.data.user.name", operator=eq, expected="张三"
    - 检查字段存在：target=json_body, path="$.token", operator=exists
    - 检查响应时间：target=response_time, operator=lt, expected=1000
    """
    target: AssertionTarget
    operator: AssertionOperator
    # jsonpath 或 header name，不是所有 target 都需要
    path: Optional[str] = None
    # 期望值，exists/is_null 等不需要
    expected: Optional[Any] = None
    # 断言描述，用于报告
    description: str = ""


class AssertionResult(BaseModel):
    """
    单条断言的执行结果
    不管成功失败，都包含完整的上下文信息
    """
    rule: AssertionRule  # 原始规则
    passed: bool  # 是否通过
    actual: Any = None  # 实际值
    expected: Any = None  # 期望值
    message: str = ""  # 人类可读的描述
    suggestion: str = ""  # 失败时的修复建议（迭代三由 AI 填充）
    duration_ms: float = 0.0  # 这条断言的耗时