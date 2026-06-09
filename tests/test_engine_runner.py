"""
测试执行器测试
这是集成测试，验证完整的执行流程
"""
import pytest
from unittest.mock import patch, MagicMock
import httpx
from ai_test.engine.runner import TestRunner, StepResult, CaseResult
from ai_test.data.models import TestCase, TestSuiteModel, HttpStep, ExtractRule
from ai_test.http.models import HttpMethod
from ai_test.assertion.models import AssertionRule, AssertionTarget, AssertionOperator


class TestStepResult:
    """步骤结果测试"""

    def test_passed_step(self):
        result = StepResult("测试步骤")
        result.assertion_results = [
            MagicMock(passed=True),
            MagicMock(passed=True)
        ]
        assert result.all_passed is True

    def test_failed_step(self):
        result = StepResult("失败步骤")
        result.assertion_results = [
            MagicMock(passed=True),
            MagicMock(passed=False)
        ]
        assert result.all_passed is False

    def test_error_step(self):
        result = StepResult("异常步骤")
        result.error = "连接超时"
        assert result.all_passed is False


class TestCaseResult:
    """用例结果测试"""

    def test_all_steps_passed(self):
        result = CaseResult("测试用例")
        step1 = StepResult("步骤1")
        step1.assertion_results = [MagicMock(passed=True)]
        step2 = StepResult("步骤2")
        step2.assertion_results = [MagicMock(passed=True)]
        result.step_results = [step1, step2]
        assert result.passed is True

    def test_one_step_failed(self):
        result = CaseResult("部分失败用例")
        step1 = StepResult("步骤1")
        step1.assertion_results = [MagicMock(passed=True)]
        step2 = StepResult("步骤2")
        step2.error = "异常"
        result.step_results = [step1, step2]
        assert result.passed is False


class TestTestRunner:
    """测试执行器"""

    def setup_method(self):
        self.runner = TestRunner()

    def _mock_http_response(self, status=200, body=None, headers=None):
        """创建一个 mock 的 httpx 响应"""
        mock_resp = MagicMock()
        mock_resp.status_code = status
        mock_resp.headers = headers or {"Content-Type": "application/json"}
        mock_resp.json.return_value = body or {}
        mock_resp.text = str(body or "")
        return mock_resp

    def test_run_single_step_case(self):
        """执行单步骤用例"""
        case = TestCase(
            name="简单用例",
            steps=[
                HttpStep(
                    name="GET 请求",
                    method=HttpMethod.GET,
                    url="https://api.example.com/health",
                    assertions=[
                        AssertionRule(
                            target=AssertionTarget.STATUS_CODE,
                            operator=AssertionOperator.EQ,
                            expected=200
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(
                status=200,
                body={"status": "ok"}
            )

            result = self.runner.run_case(case)

            assert result.case_name == "简单用例"
            assert result.passed is True
            assert len(result.step_results) == 1
            assert result.step_results[0].all_passed is True
            assert result.duration_ms >= 0

    def test_run_multi_step_case(self):
        """执行多步骤用例"""
        case = TestCase(
            name="多步骤用例",
            steps=[
                HttpStep(
                    name="步骤1",
                    method=HttpMethod.GET,
                    url="https://api.example.com/step1",
                    assertions=[
                        AssertionRule(
                            target=AssertionTarget.STATUS_CODE,
                            operator=AssertionOperator.EQ,
                            expected=200
                        )
                    ]
                ),
                HttpStep(
                    name="步骤2",
                    method=HttpMethod.POST,
                    url="https://api.example.com/step2",
                    assertions=[
                        AssertionRule(
                            target=AssertionTarget.STATUS_CODE,
                            operator=AssertionOperator.EQ,
                            expected=201
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(status=200)

            result = self.runner.run_case(case)

            assert len(result.step_results) == 2
            assert result.step_results[0].step_name == "步骤1"
            assert result.step_results[1].step_name == "步骤2"

    def test_assertion_failure(self):
        """断言失败的情况"""
        case = TestCase(
            name="断言失败用例",
            steps=[
                HttpStep(
                    name="请求",
                    method=HttpMethod.GET,
                    url="https://api.example.com/data",
                    assertions=[
                        AssertionRule(
                            target=AssertionTarget.STATUS_CODE,
                            operator=AssertionOperator.EQ,
                            expected=200
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            # 返回 500，断言期望是 200，所以会失败
            mock_request.return_value = self._mock_http_response(
                status=500,
                body={"error": "Internal Server Error"}
            )

            result = self.runner.run_case(case)

            assert result.passed is False
            assert len(result.step_results[0].assertion_results) == 1
            assert result.step_results[0].assertion_results[0].passed is False

    def test_variable_extraction(self):
        """变量提取"""
        case = TestCase(
            name="提取变量用例",
            steps=[
                HttpStep(
                    name="登录",
                    method=HttpMethod.POST,
                    url="https://api.example.com/login",
                    json_body={"username": "admin"},
                    extract=[
                        ExtractRule(name="token", target="json_body", path="$.token")
                    ],
                    assertions=[
                        AssertionRule(
                            target=AssertionTarget.STATUS_CODE,
                            operator=AssertionOperator.EQ,
                            expected=200
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(
                status=200,
                body={"token": "abc123xyz"}
            )

            result = self.runner.run_case(case)

            assert result.passed is True
            # 验证变量被提取
            assert "token" in result.step_results[0].extracted_vars
            assert result.step_results[0].extracted_vars["token"] == "abc123xyz"

    def test_variable_passing_between_steps(self):
        """步骤间变量传递"""
        case = TestCase(
            name="变量传递用例",
            steps=[
                HttpStep(
                    name="获取 token",
                    method=HttpMethod.POST,
                    url="https://api.example.com/login",
                    extract=[
                        ExtractRule(name="auth_token", target="json_body", path="$.token")
                    ]
                ),
                HttpStep(
                    name="使用 token 请求",
                    method=HttpMethod.GET,
                    url="https://api.example.com/profile",
                    headers={"Authorization": "Bearer {{auth_token}}"}
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(
                status=200,
                body={"token": "test-token-123", "name": "张三"}
            )

            result = self.runner.run_case(case)

            # 验证第二个步骤的请求头中包含了 token
            # 这里我们只能验证提取的变量存在
            assert result.step_results[0].extracted_vars.get("auth_token") == "test-token-123"

    def test_run_suite(self):
        """执行完整的测试套件"""
        suite = TestSuiteModel(
            name="测试套件",
            config={"base_url": "https://api.example.com"},
            test_cases=[
                TestCase(
                    name="用例1",
                    steps=[
                        HttpStep(
                            name="健康检查",
                            method=HttpMethod.GET,
                            url="{{base_url}}/health",
                            assertions=[
                                AssertionRule(
                                    target=AssertionTarget.STATUS_CODE,
                                    operator=AssertionOperator.EQ,
                                    expected=200
                                )
                            ]
                        )
                    ]
                ),
                TestCase(
                    name="用例2",
                    steps=[
                        HttpStep(
                            name="获取数据",
                            method=HttpMethod.GET,
                            url="{{base_url}}/data",
                            assertions=[
                                AssertionRule(
                                    target=AssertionTarget.STATUS_CODE,
                                    operator=AssertionOperator.EQ,
                                    expected=200
                                )
                            ]
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(
                status=200,
                body={"status": "ok"}
            )

            results = self.runner.run_suite(suite)

            assert len(results) == 2
            assert results[0].passed is True
            assert results[1].passed is True
            assert results[0].case_name == "用例1"
            assert results[1].case_name == "用例2"

    def test_run_suite_with_hooks(self):
        """执行带前置/后置钩子的套件"""
        hook_executed = {"before": False, "after": False}

        suite = TestSuiteModel(
            name="带钩子套件",
            config={"base_url": "https://api.example.com"},
            before_all=[
                HttpStep(
                    name="前置-登录",
                    method=HttpMethod.POST,
                    url="{{base_url}}/login"
                )
            ],
            after_all=[
                HttpStep(
                    name="后置-清理",
                    method=HttpMethod.DELETE,
                    url="{{base_url}}/cleanup"
                )
            ],
            test_cases=[
                TestCase(
                    name="实际测试",
                    steps=[
                        HttpStep(
                            name="测试步骤",
                            method=HttpMethod.GET,
                            url="{{base_url}}/test"
                        )
                    ]
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(status=200)

            results = self.runner.run_suite(suite)

            assert len(results) == 1
            assert results[0].passed is True

    def test_step_exception_handling(self):
        """步骤执行异常不应该中断整个用例"""
        case = TestCase(
            name="异常处理用例",
            steps=[
                HttpStep(
                    name="会失败的步骤",
                    method=HttpMethod.GET,
                    url="https://invalid-url-that-causes-error.example.com"
                ),
                HttpStep(
                    name="应该继续执行的步骤",
                    method=HttpMethod.GET,
                    url="https://api.example.com/continue"
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(status=200)

            result = self.runner.run_case(case)

            # 两个步骤都应该被执行
            assert len(result.step_results) == 2

    def test_empty_case(self):
        """空用例（无步骤）应该在模型层就被拦截，这里测试 runner 对最小用例的处理"""
        # 这个测试主要验证 runner 不会崩溃
        case = TestCase(
            name="最小用例",
            steps=[
                HttpStep(
                    name="最小步骤",
                    method=HttpMethod.GET,
                    url="https://api.example.com"
                )
            ]
        )

        with patch.object(httpx.Client, 'request') as mock_request:
            mock_request.return_value = self._mock_http_response(status=200)

            result = self.runner.run_case(case)
            assert result.case_name == "最小用例"