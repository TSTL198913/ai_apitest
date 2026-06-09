"""断言引擎的单元测试 - 框架也要保证质量"""
import pytest
from ai_test.assertion.engine import AssertionEngine, _jsonpath_get
from ai_test.assertion.models import AssertionRule, AssertionTarget, AssertionOperator
from ai_test.http.models import HttpResponse


class TestJsonpathGet:
    def test_simple_key(self):
        data = {"name": "张三", "age": 30}
        assert _jsonpath_get(data, "$.name") == "张三"

    def test_nested_key(self):
        data = {"user": {"name": "张三"}}
        assert _jsonpath_get(data, "$.user.name") == "张三"

    def test_array_index(self):
        data = {"users": [{"id": 1}, {"id": 2}]}
        assert _jsonpath_get(data, "$.users[1].id") == 2

    def test_not_found(self):
        data = {"name": "张三"}
        assert _jsonpath_get(data, "$.age") is None


class TestAssertionEngine:
    def setup_method(self):
        self.engine = AssertionEngine()
        self.response = HttpResponse(
            status_code=200,
            headers={"Content-Type": "application/json"},
            body={"data": {"name": "张三", "age": 30}},
            raw_body='{"data": {"name": "张三", "age": 30}}',
            elapsed_ms=150.0
        )

    def test_status_code_pass(self):
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        results = self.engine.execute(self.response, [rule])
        assert results[0].passed

    def test_jsonpath_eq_pass(self):
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.data.name",
            operator=AssertionOperator.EQ,
            expected="张三"
        )
        results = self.engine.execute(self.response, [rule])
        assert results[0].passed

    def test_jsonpath_eq_fail(self):
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.data.name",
            operator=AssertionOperator.EQ,
            expected="李四"
        )
        results = self.engine.execute(self.response, [rule])
        assert not results[0].passed
        assert results[0].actual == "张三"

    def test_exists_pass(self):
        rule = AssertionRule(
            target=AssertionTarget.JSON_BODY,
            path="$.data.age",
            operator=AssertionOperator.EXISTS
        )
        results = self.engine.execute(self.response, [rule])
        assert results[0].passed

    def test_response_time(self):
        rule = AssertionRule(
            target=AssertionTarget.RESPONSE_TIME,
            operator=AssertionOperator.LT,
            expected=1000
        )
        results = self.engine.execute(self.response, [rule])
        assert results[0].passed