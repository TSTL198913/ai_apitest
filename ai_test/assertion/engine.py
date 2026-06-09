"""
断言引擎：执行断言并生成结构化结果
"""
import json
import re
from typing import Any
from .models import AssertionRule, AssertionResult, AssertionTarget, AssertionOperator
from ..http.models import HttpResponse


# 简单的 jsonpath 实现，避免引入外部依赖
# 如果 jsonpath 复杂，后续可以换成 jsonpath-ng 库
# def _jsonpath_get(data: Any, path: str) -> Any:
#     """
#     简单的 jsonpath 取值
#     支持 $.key.subkey 和 $.array[0].key
#     """
#     if not path.startswith("$"):
#         raise ValueError(f"jsonpath 必须以 $ 开头: {path}")
#
#     # 去掉开头的 $
#     if path == "$":
#         return data
#
#     parts = path[2:].split(".")  # "$.data.name" -> ["data", "name"]
#     current = data
#
#     for part in parts:
#         # 处理数组索引 array[0]
#         if "[" in part and part.endswith("]"):
#             name, idx_str = part.split("[")
#             idx = int(idx_str[:-1])
#             if isinstance(current, dict):
#                 current = current.get(name)
#             if isinstance(current, list) and 0 <= idx < len(current):
#                 current = current[idx]
#             else:
#                 return None
#         else:
#             if isinstance(current, dict):
#                 current = current.get(part)
#             else:
#                 return None
#
#         if current is None:
#             return None
#
#     return current
import re
from jsonpath_ng import parse as jsonpath_parse
from jsonpath_ng.exceptions import JsonPathParserError


def _jsonpath_get(data: Any, path: str) -> Any:
    """
    jsonpath 取值，支持完整语法：
    - $.key.subkey
    - $[0].name
    - $.users[*].name
    - $.users[0].address.city
    - $.users[?(@.age > 18)].name
    """
    if not path or not path.startswith("$"):
        raise ValueError(f"jsonpath 必须以 $ 开头: {path}")

    if path == "$":
        return data

    try:
        expr = jsonpath_parse(path)
        matches = expr.find(data)
        if not matches:
            return None
        # 单个匹配返回值本身，多个匹配返回列表
        if len(matches) == 1:
            return matches[0].value
        return [m.value for m in matches]
    except JsonPathParserError as e:
        raise ValueError(f"jsonpath 语法错误: {path}, 原因: {e}")

class AssertionEngine:
    """
    断言执行引擎

    设计思路：
    - 每条断言独立执行，互不影响
    - 失败时包含完整的上下文（期望值、实际值、断言描述）
    - 支持多种断言目标和比较方式
    """

    def execute(self, response: HttpResponse, rules: list[AssertionRule]) -> list[AssertionResult]:
        """执行一组断言规则，返回结果列表"""
        results = []
        for rule in rules:
            result = self._execute_single(response, rule)
            results.append(result)
        return results

    def _execute_single(self, response: HttpResponse, rule: AssertionRule) -> AssertionResult:
        """执行单条断言"""
        try:
            # 1. 获取实际值
            actual = self._get_actual_value(response, rule.target, rule.path)

            # 2. 执行比较
            passed, message = self._compare(actual, rule.operator, rule.expected)

            return AssertionResult(
                rule=rule,
                passed=passed,
                actual=actual,
                expected=rule.expected,
                message=message or rule.description or f"{rule.target} {rule.operator} {rule.expected}"
            )
        except Exception as e:
            return AssertionResult(
                rule=rule,
                passed=False,
                actual=None,
                expected=rule.expected,
                message=f"断言执行异常: {str(e)}"
            )

    def _get_actual_value(self, response: HttpResponse, target: AssertionTarget, path: str = None) -> Any:
        """根据断言目标从响应中提取实际值"""
        if target == AssertionTarget.STATUS_CODE:
            return response.status_code
        elif target == AssertionTarget.HEADER:
            if not path:
                raise ValueError("检查 header 时必须指定 path（header name）")

                # 大小写不敏感查找
            path_lower = path.lower()
            for key, value in response.headers.items():
                if key.lower() == path_lower:
                    return value
            return None
            # return response.headers.get(path)
        elif target == AssertionTarget.JSON_BODY:
            if not path:
                return response.body
            return _jsonpath_get(response.body, path)
        elif target == AssertionTarget.RESPONSE_TIME:
            return response.elapsed_ms
        elif target == AssertionTarget.TEXT_BODY:
            return response.raw_body
        else:
            raise ValueError(f"不支持的断言目标: {target}")

    # 在 _compare 方法之前加这个
    def _format_value(self, value: Any, max_length: int = 100) -> str:
        """格式化值用于展示，过长的截断"""
        if value is None:
            return "None"

        if isinstance(value, (list, dict)):
            text = str(value)
            if len(text) > max_length:
                return text[:max_length] + f"... [共{len(value)}项]"
            return text

        text = str(value)
        if len(text) > max_length:
            return text[:max_length] + "..."
        return text

    def _compare(self, actual: Any, operator: AssertionOperator, expected: Any) -> tuple[bool, str]:
        """执行比较操作"""
        if operator == AssertionOperator.EQ:
            passed = actual == expected
            if passed:
                return True, f"等于 {expected}"
            else:
                if isinstance(expected, int) and 100 <= expected < 600:
                    return False, self._http_status_failure_message(actual, expected)
                return False, f"期望等于 {expected}，实际 {self._format_value(actual)}"

        elif operator == AssertionOperator.NE:
            passed = actual != expected
            return passed, f"期望不等于 {expected}，实际 {actual}"

        elif operator == AssertionOperator.GT:
            passed = actual > expected
            return passed, f"期望大于 {expected}，实际 {actual}"

        elif operator == AssertionOperator.LT:
            passed = actual < expected
            return passed, f"期望小于 {expected}，实际 {actual}"

        elif operator == AssertionOperator.GTE:
            passed = actual >= expected
            return passed, f"期望大于等于 {expected}，实际 {actual}"

        elif operator == AssertionOperator.LTE:
            passed = actual <= expected
            return passed, f"期望小于等于 {expected}，实际 {actual}"

        elif operator == AssertionOperator.CONTAINS:
            if isinstance(actual, str) and isinstance(expected, str):
                passed = expected in actual
            elif isinstance(actual, (list, tuple)):
                passed = expected in actual
            elif isinstance(actual, dict):
                passed = expected in actual.values()
            else:
                passed = False
            return passed, f"期望包含 {expected}，实际 {actual}"

        elif operator == AssertionOperator.MATCHES:
            if not isinstance(expected, str):
                raise ValueError("正则匹配的期望值必须是字符串")
            passed = bool(re.search(expected, str(actual)))
            return passed, f"期望匹配正则 /{expected}/，实际 {actual}"

        elif operator == AssertionOperator.EXISTS:
            passed = actual is not None
            return passed, f"期望存在，实际 {'存在' if passed else '不存在'}"

        elif operator == AssertionOperator.NOT_EXISTS:
            passed = actual is None
            return passed, f"期望不存在，实际 {'不存在' if passed else '存在'}"

        elif operator == AssertionOperator.IS_NULL:
            passed = actual is None
            return passed, f"期望为 null，实际 {actual}"

        elif operator == AssertionOperator.IS_NOT_NULL:
            passed = actual is not None
            return passed, f"期望不为 null，实际 {actual}"

        else:
            raise ValueError(f"不支持的比较运算符: {operator}")

    def _http_status_failure_message(self, actual: int, expected: int) -> str:
        """生成 HTTP 状态码失败的人类可读消息"""
        meanings = {
            200: "请求成功", 201: "资源已创建", 204: "无内容",
            301: "永久重定向", 302: "临时重定向",
            400: "请求参数不合法", 401: "未认证(token过期或无效)",
            403: "无权限", 404: "资源不存在", 405: "HTTP方法不允许",
            408: "请求超时", 409: "资源冲突", 422: "语义错误",
            429: "请求限流",
            500: "服务器内部错误", 502: "网关错误(上游不可达)",
            503: "服务不可用", 504: "网关超时(上游响应慢)",
        }

        actual_msg = meanings.get(actual, "未知状态码")
        expected_msg = meanings.get(expected, "未知状态码")
        message = f"期望 {expected}({expected_msg})，实际 {actual}({actual_msg})"

        suggestions = {
            500: "检查服务端日志，查看未捕获异常",
            502: "检查上游服务是否正常运行，网关配置是否正确",
            503: "服务可能正在重启或过载，检查容器状态",
            504: "上游服务响应超时，检查慢查询或第三方调用",
            401: "检查 token 是否过期，登录步骤是否正确提取了 token",
            403: "检查测试账号权限配置",
            404: "检查 URL 是否正确，资源是否已被清理",
            429: "请求频率过高，检查限流配置或增加步骤间隔",
        }

        if actual in suggestions:
            message += f"\n  💡 建议: {suggestions[actual]}"

        return message