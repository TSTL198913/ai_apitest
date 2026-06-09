"""
断言模型校验测试
验证 AssertionRule 和 AssertionResult 的创建、序列化、校验
"""
import pytest
from pydantic import ValidationError
from ai_test.assertion.models import (
    AssertionRule, AssertionResult,
    AssertionTarget, AssertionOperator
)


class TestAssertionTarget:
    """断言目标的枚举值"""

    def test_all_targets_exist(self):
        targets = [t.value for t in AssertionTarget]
        assert "status_code" in targets
        assert "json_body" in targets
        assert "header" in targets
        assert "response_time" in targets
        assert "text_body" in targets


class TestAssertionOperator:
    """断言运算符的枚举值"""

    def test_all_operators_exist(self):
        operators = [o.value for o in AssertionOperator]
        assert "eq" in operators
        assert "ne" in operators
        assert "gt" in operators
        assert "lt" in operators
        assert "contains" in operators
        assert "matches" in operators
        assert "exists" in operators
        assert "not_exists" in operators
        assert "is_null" in operators
        assert "is_not_null" in operators


class TestAssertionRule:
    """断言规则模型测试"""

    def test_minimal_rule(self):
        """最小断言规则：只检查状态码"""
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        assert rule.target == AssertionTarget.STATUS_CODE
        assert rule.expected == 200
        assert rule.path is None
        assert rule.description == ""

    def test_jsonpath_rule(self):
        """JSON 路径断言"""
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.data.name",
            operator=AssertionOperator.EQ,
            expected="张三",
            description="用户名应为张三"
        )
        assert rule.path == "$.data.name"
        assert rule.description == "用户名应为张三"

    def test_exists_rule_no_expected_needed(self):
        """exists 运算符不需要 expected"""
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.token",
            operator=AssertionOperator.EXISTS
        )
        assert rule.expected is None

    def test_header_rule(self):
        """检查响应头"""
        rule = AssertionRule(
            target=AssertionTarget.HEADER,
            path="Content-Type",
            operator=AssertionOperator.CONTAINS,
            expected="application/json"
        )
        assert rule.target == AssertionTarget.HEADER

    def test_response_time_rule(self):
        """检查响应时间"""
        rule = AssertionRule(
            target=AssertionTarget.RESPONSE_TIME,
            operator=AssertionOperator.LT,
            expected=1000,
            description="响应时间应小于1秒"
        )
        assert rule.target == AssertionTarget.RESPONSE_TIME
        assert rule.expected == 1000

    def test_serialization(self):
        """断言规则序列化"""
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        d = rule.model_dump()
        assert d["target"] == "status_code"
        assert d["operator"] == "eq"
        assert d["expected"] == 200


class TestAssertionResult:
    """断言结果模型测试"""

    def test_passed_result(self):
        """通过的断言结果"""
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        result = AssertionResult(
            rule=rule,
            passed=True,
            actual=200,
            expected=200,
            message="状态码检查通过"
        )
        assert result.passed is True
        assert result.actual == 200

    def test_failed_result(self):
        """失败的断言结果"""
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.data.name",
            operator=AssertionOperator.EQ,
            expected="张三"
        )
        result = AssertionResult(
            rule=rule,
            passed=False,
            actual="李四",
            expected="张三",
            message="期望等于 张三，实际 李四"
        )
        assert result.passed is False
        assert result.actual == "李四"
        assert "李四" in result.message

    def test_result_with_suggestion(self):
        """带 AI 建议的断言结果"""
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        result = AssertionResult(
            rule=rule,
            passed=False,
            actual=404,
            expected=200,
            message="期望 200，实际 404",
            suggestion="检查资源是否存在或 URL 是否正确"
        )
        assert result.suggestion != ""