"""
测试用例数据模型测试
验证 TestCase、TestSuiteModel、HttpStep、ExtractRule 的创建和校验
"""
import pytest
from pydantic import ValidationError
from ai_test.data.models import TestCase, TestSuiteModel, HttpStep, ExtractRule
from ai_test.http.models import HttpMethod
from ai_test.assertion.models import AssertionRule, AssertionTarget, AssertionOperator


class TestExtractRule:
    """变量提取规则"""

    def test_extract_from_json_body(self):
        rule = ExtractRule(
            name="token",
            target="json_body",
            path="$.data.token"
        )
        assert rule.name == "token"
        assert rule.target == "json_body"

    def test_extract_from_header(self):
        rule = ExtractRule(
            name="request_id",
            target="header",
            path="X-Request-Id"
        )
        assert rule.target == "header"

    def test_extract_from_status_code(self):
        rule = ExtractRule(
            name="status",
            target="status_code",
            path="$"
        )
        assert rule.target == "status_code"

    def test_invalid_target_raises_error(self):
        """非法的提取目标应该报错"""
        with pytest.raises(ValidationError):
            ExtractRule(
                name="test",
                target="invalid_target",  # 不在 Literal 中
                path="$"
            )


class TestHttpStep:
    """HTTP 步骤模型"""

    def test_minimal_step(self):
        step = HttpStep(
            name="获取用户",
            method=HttpMethod.GET,
            url="https://api.example.com/users"
        )
        assert step.name == "获取用户"
        assert step.extract == []
        assert step.assertions == []
        assert step.timeout == 30

    def test_step_with_extract(self):
        step = HttpStep(
            name="登录",
            method=HttpMethod.POST,
            url="https://api.example.com/login",
            json_body={"username": "admin"},
            extract=[
                ExtractRule(name="token", target="json_body", path="$.token")
            ]
        )
        assert len(step.extract) == 1
        assert step.extract[0].name == "token"

    def test_step_with_assertions(self):
        step = HttpStep(
            name="检查用户",
            method=HttpMethod.GET,
            url="https://api.example.com/users/1",
            assertions=[
                AssertionRule(
                    target=AssertionTarget.STATUS_CODE,
                    operator=AssertionOperator.EQ,
                    expected=200
                )
            ]
        )
        assert len(step.assertions) == 1

    def test_template_url(self):
        """URL 可以包含模板变量"""
        step = HttpStep(
            name="动态获取",
            method=HttpMethod.GET,
            url="{{base_url}}/users/{{user_id}}"
        )
        assert "{{base_url}}" in step.url


class TestTestCase:
    """测试用例模型"""

    def test_minimal_case(self):
        case = TestCase(
            name="简单测试",
            steps=[
                HttpStep(
                    name="请求",
                    method=HttpMethod.GET,
                    url="https://example.com"
                )
            ]
        )
        assert case.name == "简单测试"
        assert case.tags == []
        assert case.variables == {}
        assert len(case.steps) == 1

    def test_case_with_tags(self):
        case = TestCase(
            name="冒烟测试",
            tags=["smoke", "critical"],
            steps=[
                HttpStep(
                    name="健康检查",
                    method=HttpMethod.GET,
                    url="https://example.com/health"
                )
            ]
        )
        assert "smoke" in case.tags
        assert "critical" in case.tags

    def test_case_with_variables(self):
        case = TestCase(
            name="参数化测试",
            variables={"user_id": "123", "env": "staging"},
            steps=[
                HttpStep(
                    name="获取用户",
                    method=HttpMethod.GET,
                    url="{{base_url}}/users/{{user_id}}"
                )
            ]
        )
        assert case.variables["user_id"] == "123"
        assert case.variables["env"] == "staging"

    def test_case_multi_steps(self):
        """多步骤用例：登录 → 查询 → 更新"""
        case = TestCase(
            name="用户完整流程",
            steps=[
                HttpStep(
                    name="登录",
                    method=HttpMethod.POST,
                    url="{{base_url}}/login",
                    json_body={"username": "admin", "password": "123"},
                    extract=[ExtractRule(name="token", target="json_body", path="$.token")]
                ),
                HttpStep(
                    name="查询个人信息",
                    method=HttpMethod.GET,
                    url="{{base_url}}/profile",
                    headers={"Authorization": "Bearer {{token}}"}
                ),
                HttpStep(
                    name="更新个人信息",
                    method=HttpMethod.PUT,
                    url="{{base_url}}/profile",
                    headers={"Authorization": "Bearer {{token}}"},
                    json_body={"name": "新名字"}
                )
            ]
        )
        assert len(case.steps) == 3
        assert case.steps[1].headers["Authorization"] == "Bearer {{token}}"

    def test_empty_steps_raises_error(self):
        """空步骤列表应该报错"""
        with pytest.raises(ValidationError):
            TestCase(name="空用例", steps=[])

    def test_case_serialization(self):
        """序列化后可以反序列化"""
        case = TestCase(
            name="序列化测试",
            tags=["smoke"],
            steps=[
                HttpStep(
                    name="请求",
                    method=HttpMethod.GET,
                    url="https://example.com"
                )
            ]
        )
        data = case.model_dump()
        restored = TestCase(**data)
        assert restored.name == "序列化测试"
        assert restored.tags == ["smoke"]


class TestTSuiteModel:
    """测试套件模型"""

    def test_minimal_suite(self):
        suite = TestSuiteModel(
            name="基础测试套件",
            test_cases=[
                TestCase(
                    name="用例1",
                    steps=[HttpStep(name="步骤1", method=HttpMethod.GET, url="https://example.com")]
                )
            ]
        )
        assert suite.name == "基础测试套件"
        assert len(suite.test_cases) == 1

    def test_suite_with_config(self):
        # suite = TestSuiteModel(
        #     name="带配置的套件",
        #     config={"base_url": "https://api.example.com", "env": "staging"},
        #     test_cases=[]
        # )
        # # 注意：空 test_cases 会触发校验错误
        # # 这是预期的，因为套件至少需要一个用例
        """带配置的套件"""
        suite = TestSuiteModel(
            name="带配置的套件",
            config={"base_url": "https://api.example.com", "env": "staging"},
            test_cases=[
                TestCase(
                    name="用例1",
                    steps=[HttpStep(name="步骤", method=HttpMethod.GET, url="{{base_url}}/test")]
                )
            ]
        )
        assert suite.config["base_url"] == "https://api.example.com"
        assert suite.config["env"] == "staging"

    def test_suite_with_hooks(self):
        suite = TestSuiteModel(
            name="带钩子的套件",
            config={"base_url": "https://api.example.com"},
            before_all=[
                HttpStep(
                    name="登录",
                    method=HttpMethod.POST,
                    url="{{base_url}}/login",
                    json_body={"username": "admin"}
                )
            ],
            after_all=[
                HttpStep(
                    name="清理",
                    method=HttpMethod.DELETE,
                    url="{{base_url}}/cleanup"
                )
            ],
            test_cases=[
                TestCase(
                    name="实际测试",
                    steps=[HttpStep(name="检查", method=HttpMethod.GET, url="{{base_url}}/status")]
                )
            ]
        )
        assert len(suite.before_all) == 1
        assert len(suite.after_all) == 1
        assert suite.before_all[0].name == "登录"

    def test_empty_test_cases_raises_error(self):
        """套件必须包含至少一个用例"""
        with pytest.raises(ValidationError):
            TestSuiteModel(name="空套件", test_cases=[])

    def test_suite_serialization(self):
        """套件序列化测试"""
        suite = TestSuiteModel(
            name="序列化套件",
            config={"base_url": "https://api.example.com"},
            test_cases=[
                TestCase(
                    name="用例",
                    steps=[HttpStep(name="步骤", method=HttpMethod.GET, url="{{base_url}}/test")]
                )
            ]
        )
        data = suite.model_dump()
        restored = TestSuiteModel(**data)
        assert restored.name == "序列化套件"
        assert restored.config["base_url"] == "https://api.example.com"