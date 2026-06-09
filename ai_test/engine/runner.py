"""
测试用例执行器：编排整个执行流程
"""
import time
from typing import Optional
from .context import ExecutionContext
from ..http.client import HttpClient
from ..http.models import HttpRequest, HttpMethod
from ..assertion.engine import AssertionEngine
from ..assertion.models import AssertionResult
from ..data.models import TestCase, TestSuiteModel, HttpStep, ExtractRule


class StepResult:
    """单个步骤的执行结果"""

    def __init__(self, step_name: str):
        self.step_name = step_name
        self.passed: bool = True
        self.assertion_results: list[AssertionResult] = []
        self.extracted_vars: dict = {}
        self.duration_ms: float = 0.0
        self.error: Optional[str] = None

        self.request = None  # HttpRequest 对象
        self.response = None  # HttpResponse 对象

    @property
    def all_passed(self) -> bool:
        return all(r.passed for r in self.assertion_results) and self.error is None


class CaseResult:
    """单个用例的执行结果"""

    def __init__(self, case_name: str):
        self.case_name = case_name
        self.step_results: list[StepResult] = []
        self.duration_ms: float = 0.0

    @property
    def passed(self) -> bool:
        return all(s.all_passed for s in self.step_results)


class TestRunner:
    """
    测试执行器

    执行流程：
    1. 加载用例（YAML → Pydantic 模型）
    2. 初始化上下文（变量、HTTP 客户端）
    3. 按步骤执行，每步：解析变量 → 发送请求 → 提取变量 → 执行断言
    4. 收集结果
    """

    def __init__(self, http_client: HttpClient = None):
        self.http_client = http_client or HttpClient()
        self.assertion_engine = AssertionEngine()

    def run_suite(self, suite: TestSuiteModel) -> list[CaseResult]:
        """执行一个测试套件"""
        context = ExecutionContext(suite.config)
        context.add_suite_vars(suite.variables if hasattr(suite, 'variables') else {})

        # 执行前置步骤
        if suite.before_all:
            self._execute_hooks(suite.before_all, context, "before_all")

        # 执行所有用例
        results = []
        for case in suite.test_cases:
            result = self.run_case(case, context)
            results.append(result)

        # 执行后置步骤
        if suite.after_all:
            self._execute_hooks(suite.after_all, context, "after_all")

        return results

    def run_case(self, case: TestCase, context: ExecutionContext = None) -> CaseResult:
        """执行单个测试用例"""
        if context is None:
            context = ExecutionContext()

        context.add_case_vars(case.variables)

        result = CaseResult(case.name)
        start_time = time.time()

        for step in case.steps:
            # 检查条件跳过
            if step.skip_if and context.resolve(step.skip_if):
                continue

            step_result = self._execute_step(step, context)
            result.step_results.append(step_result)

            # 如果步骤失败，根据配置决定是否继续
            # 这里默认继续执行，后续可以加 fail-fast 选项

        result.duration_ms = (time.time() - start_time) * 1000
        return result

    def _execute_step(self, step: HttpStep, context: ExecutionContext) -> StepResult:
        """执行单个 HTTP 步骤"""
        result = StepResult(step.name)
        step_start = time.time()

        try:
            # 1. 解析模板变量
            resolved_url = context.resolve(step.url)
            resolved_headers = context.resolve(step.headers)
            resolved_params = context.resolve(step.params)
            resolved_body = context.resolve(step.json_body)

            # 2. 构造请求
            request = HttpRequest(
                method=step.method,
                url=resolved_url,
                headers=resolved_headers,
                params=resolved_params,
                json_body=resolved_body,
                timeout=step.timeout
            )

            # 3. 发送请求
            response = self.http_client.execute(request)

            # 保存请求和响应到结果
            result.request = request
            result.response = response

            # 4. 提取变量
            extracted = self._extract_variables(response, step.extract)
            context.add_extracted_vars(extracted)
            result.extracted_vars = extracted

            # 解析断言规则中的模板变量
            resolved_assertions = []
            for rule in step.assertions:
                resolved_rule = rule.model_copy()
                if resolved_rule.expected is not None and isinstance(resolved_rule.expected, str):
                    resolved_rule.expected = context.resolve(resolved_rule.expected)
                resolved_assertions.append(resolved_rule)

            # 5. 执行断言
            result.assertion_results = self.assertion_engine.execute(response, resolved_assertions)

        except Exception as e:
            result.error = str(e)
            # 异常时也保存请求信息
            try:
                result.request = request
            except NameError:
                pass

        result.duration_ms = (time.time() - step_start) * 1000
        return result

    def _extract_variables(self, response, rules: list[ExtractRule]) -> dict:
        """从响应中提取变量"""
        extracted = {}
        from ..assertion.engine import _jsonpath_get

        for rule in rules:
            if rule.target == "json_body":
                value = _jsonpath_get(response.body, rule.path)
            elif rule.target == "header":
                value = response.headers.get(rule.path)
            elif rule.target == "status_code":
                value = response.status_code
            elif rule.target == "text_body":
                value = response.raw_body
            else:
                value = None

            extracted[rule.name] = value

        return extracted

    def _execute_hooks(self, steps: list[HttpStep], context: ExecutionContext, hook_name: str):
        """执行钩子步骤（before_all/after_all）"""
        for step in steps:
            try:
                self._execute_step(step, context)
            except Exception as e:
                print(f"警告: {hook_name} 步骤 '{step.name}' 执行失败: {e}")