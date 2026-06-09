"""
执行报告收集器：将执行结果整理成结构化数据
"""
import json
from dataclasses import dataclass, field
from typing import Any, Optional
from ..engine.runner import CaseResult, StepResult
from ..http.models import HttpResponse


@dataclass
class StepTrace:
    """单个步骤的完整执行记录"""
    name: str
    passed: bool
    duration_ms: float
    # 请求信息
    request_method: str = ""
    request_url: str = ""
    request_headers: dict = None
    request_body: Optional[dict] = None
    # 响应信息
    response_status: int = 0
    response_headers: dict = None
    response_body_summary: str = ""
    response_body_full: Optional[dict] = None
    # 断言
    assertions: list[dict] = None
    # 变量
    extracted_vars: dict = None
    # 错误
    error: str = ""
    # 链路追踪
    trace_id: str = ""
    upstream_error: str = ""

    def __post_init__(self):
        if self.request_headers is None:
            self.request_headers = {}
        if self.response_headers is None:
            self.response_headers = {}
        if self.assertions is None:
            self.assertions = []
        if self.extracted_vars is None:
            self.extracted_vars = {}


@dataclass
class CaseTrace:
    """单个用例的完整执行记录"""
    name: str
    passed: bool
    duration_ms: float
    steps: list[StepTrace] = field(default_factory=list)


@dataclass
class SuiteReport:
    """套件执行报告"""
    name: str
    total: int = 0
    passed: int = 0
    failed: int = 0
    duration_ms: float = 0.0
    cases: list[CaseTrace] = field(default_factory=list)


class ReportCollector:
    """
    报告收集器

    职责：
    1. 从执行结果中提取关键信息
    2. 对响应体做截断处理
    3. 自动提取 trace_id 和上游错误信息
    4. 统计通过/失败
    """

    MAX_BODY_LENGTH = 500

    def collect(self, suite_name: str, results: list[CaseResult]) -> SuiteReport:
        """从执行结果生成报告"""
        report = SuiteReport(name=suite_name)

        for case_result in results:
            case_trace = self._collect_case(case_result)
            report.cases.append(case_trace)

            if case_trace.passed:
                report.passed += 1
            else:
                report.failed += 1

            report.total += 1
            report.duration_ms += case_trace.duration_ms

        return report

    def _collect_case(self, case_result: CaseResult) -> CaseTrace:
        """收集单个用例的执行信息"""
        trace = CaseTrace(
            name=case_result.case_name,
            passed=case_result.passed,
            duration_ms=case_result.duration_ms
        )

        for step_result in case_result.step_results:
            step_trace = StepTrace(
                name=step_result.step_name,
                passed=step_result.all_passed,
                duration_ms=step_result.duration_ms,
                extracted_vars=step_result.extracted_vars,
                error=step_result.error or ""
            )

            # 从 step_result 中提取请求/响应信息
            if hasattr(step_result, 'request') and step_result.request:
                step_trace.request_method = step_result.request.method.value
                step_trace.request_url = step_result.request.url
                step_trace.request_headers = self._sanitize_headers(
                    step_result.request.headers
                )
                step_trace.request_body = step_result.request.json_body

            if hasattr(step_result, 'response') and step_result.response:
                step_trace.response_status = step_result.response.status_code
                step_trace.response_headers = dict(step_result.response.headers)
                step_trace.response_body_full = step_result.response.body
                step_trace.response_body_summary = self._summarize_body(
                    step_result.response
                )
                step_trace.trace_id = self._extract_trace_id(step_result.response)
                step_trace.upstream_error = self._extract_upstream_error(
                    step_result.response
                )

            for a_result in step_result.assertion_results:
                step_trace.assertions.append({
                    "target": a_result.rule.target.value,
                    "path": a_result.rule.path,
                    "operator": a_result.rule.operator.value,
                    "passed": a_result.passed,
                    "expected": a_result.expected,
                    "actual": a_result.actual,
                    "message": a_result.message
                })

            trace.steps.append(step_trace)

        return trace

    def _sanitize_headers(self, headers: dict) -> dict:
        """脱敏处理请求头"""
        sensitive_keys = {
            "authorization", "cookie", "set-cookie", "x-api-key", "token"
        }
        sanitized = {}
        for k, v in headers.items():
            if k.lower() in sensitive_keys:
                sanitized[k] = v[:10] + "***" if len(v) > 10 else "***"
            else:
                sanitized[k] = v
        return sanitized

    # def _summarize_body(self, response: HttpResponse) -> str:
    #     """生成响应体摘要"""
    #     body = response.body
    #     if body is None:
    #         return "(空)"
    #
    #     if isinstance(body, dict):
    #         summary_parts = []
    #         if "error" in body:
    #             summary_parts.append(f"error={body['error']}")
    #         if "message" in body:
    #             summary_parts.append(f"message={body['message']}")
    #         if "status" in body:
    #             summary_parts.append(f"status={body['status']}")
    #         if not summary_parts:
    #             keys = list(body.keys())[:5]
    #             summary_parts.append(f"keys={keys}")
    #         summary = ", ".join(summary_parts)
    #         return self._truncate(summary, 200)
    #
    #     if isinstance(body, list):
    #         return f"(数组，{len(body)} 项)"
    #
    #     return self._truncate(str(body), 200)
    def _summarize_body(self, response: HttpResponse) -> str:
        """生成响应体摘要"""
        body = response.body
        if body is None:
            return "(空)"

        if isinstance(body, dict):
            if not body:
                return "(空对象 {})"
            summary_parts = []
            # 优先展示 error/message
            if "error" in body:
                summary_parts.append(f"error={self._truncate(str(body['error']), 80)}")
            if "message" in body:
                summary_parts.append(f"message={self._truncate(str(body['message']), 80)}")
            # 展示前3个 key 和对应的值摘要
            if not summary_parts:
                for i, (k, v) in enumerate(body.items()):
                    if i >= 3:
                        summary_parts.append(f"...共{len(body)}个字段")
                        break
                    v_str = self._truncate(str(v), 50)
                    summary_parts.append(f"{k}={v_str}")
            return ", ".join(summary_parts)

        if isinstance(body, list):
            if not body:
                return "(空数组 [])"
            # 展示第一项的前2个字段
            first = body[0]
            if isinstance(first, dict):
                keys = list(first.keys())[:2]
                preview = ", ".join(f"{k}={first[k]}" for k in keys)
                return f"(数组，{len(body)}项) 首项: {preview}"
            return f"(数组，{len(body)}项)"

        return self._truncate(str(body), 200)

    def _extract_trace_id(self, response: HttpResponse) -> str:
        """从响应中提取分布式追踪 ID"""
        trace_headers = [
            "x-trace-id", "x-request-id", "x-b3-traceid",
            "x-otel-trace-id", "x-datadog-trace-id", "traceparent"
        ]

        # for header in trace_headers:
        #     value = response.headers.get(header)
        #     if value:
        #         return value

        for header in trace_headers:
            for key, value in response.headers.items():
                if key.lower() == header.lower():
                    return value

        body = response.body
        if isinstance(body, dict):
            for key in ["trace_id", "traceId", "request_id", "requestId"]:
                if key in body:
                    return str(body[key])

        return ""

    def _extract_upstream_error(self, response: HttpResponse) -> str:
        """从响应体提取上游错误信息"""
        body = response.body
        if not isinstance(body, dict):
            return ""

        error_info = body.get("error", "")
        if isinstance(error_info, dict):
            parts = []
            if "service" in error_info:
                parts.append(f"上游服务: {error_info['service']}")
            if "message" in error_info:
                parts.append(f"原因: {error_info['message']}")
            if "code" in error_info:
                parts.append(f"错误码: {error_info['code']}")
            return " | ".join(parts) if parts else str(error_info)

        if isinstance(error_info, str) and error_info:
            return error_info

        return ""

    def _truncate(self, text: str, max_length: int = None) -> str:
        """截断长文本"""
        if max_length is None:
            max_length = self.MAX_BODY_LENGTH
        if len(text) > max_length:
            return text[:max_length] + "... [已截断]"
        return text
