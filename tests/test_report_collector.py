"""
报告收集器测试
"""
import pytest
from unittest.mock import MagicMock
from ai_test.report.collector import ReportCollector, StepTrace, CaseTrace, SuiteReport
from ai_test.engine.runner import CaseResult, StepResult
from ai_test.assertion.models import AssertionRule, AssertionResult, AssertionTarget, AssertionOperator


class TestReportCollector:

    def setup_method(self):
        self.collector = ReportCollector()

    def _create_step_result(self, name, passed=True, error=None):
        """快速创建步骤结果"""
        step = StepResult(name)
        step.passed = passed
        step.error = error
        step.duration_ms = 100.0
        rule = AssertionRule(
            target=AssertionTarget.STATUS_CODE,
            operator=AssertionOperator.EQ,
            expected=200
        )
        result = AssertionResult(
            rule=rule,
            passed=passed,
            actual=200 if passed else 500,
            expected=200,
            message="通过" if passed else "期望 200，实际 500"
        )
        step.assertion_results = [result]
        return step

    def test_collect_single_case_passed(self):
        """收集单个通过的用例"""
        case_result = CaseResult("测试用例")
        case_result.step_results = [self._create_step_result("步骤1", passed=True)]
        case_result.duration_ms = 150.0

        report = self.collector.collect("测试套件", [case_result])

        assert report.name == "测试套件"
        assert report.total == 1
        assert report.passed == 1
        assert report.failed == 0
        assert len(report.cases) == 1
        assert report.cases[0].passed is True

    def test_collect_single_case_failed(self):
        """收集单个失败的用例"""
        case_result = CaseResult("失败用例")
        case_result.step_results = [self._create_step_result("失败步骤", passed=False)]
        case_result.duration_ms = 200.0

        report = self.collector.collect("测试套件", [case_result])

        assert report.passed == 0
        assert report.failed == 1
        assert report.cases[0].passed is False

    def test_collect_mixed_results(self):
        """混合通过和失败"""
        results = [
            self._create_mock_case_result("用例1", True),
            self._create_mock_case_result("用例2", True),
            self._create_mock_case_result("用例3", False),
            self._create_mock_case_result("用例4", True),
            self._create_mock_case_result("用例5", False),
        ]

        report = self.collector.collect("混合套件", results)

        assert report.total == 5
        assert report.passed == 3
        assert report.failed == 2

    def test_collect_empty_results(self):
        """收集空结果"""
        report = self.collector.collect("空套件", [])

        assert report.total == 0
        assert report.passed == 0
        assert report.failed == 0
        assert len(report.cases) == 0

    def _create_mock_case_result(self, name, passed):
        """辅助方法：创建模拟的用例结果"""
        case = CaseResult(name)
        step = self._create_step_result("步骤", passed=passed)
        case.step_results = [step]
        case.duration_ms = 100.0
        return case

    # def test_truncate_long_text(self):
    #     """截断长文本"""
    #     long_text = "a" * 1000
    #     truncated = self.collector._truncate(long_text)
    #     assert len(truncated) <= 500 + len("[已截断]")  # 500 + 提示文本长度
    #     assert "[已截断]" in truncated

    def test_truncate_long_text(self):
        """截断长文本"""
        long_text = "a" * 1000
        truncated = self.collector._truncate(long_text)
        expected_max_length = self.collector.MAX_BODY_LENGTH + len("... [已截断]")
        assert len(truncated) == expected_max_length
        assert "[已截断]" in truncated

    def test_truncate_short_text(self):
        """短文本不截断"""
        short_text = "hello"
        result = self.collector._truncate(short_text)
        assert result == short_text

    def test_truncate_exact_length(self):
        """刚好等于限制长度的文本"""
        text = "a" * 500
        result = self.collector._truncate(text, 500)
        assert result == text