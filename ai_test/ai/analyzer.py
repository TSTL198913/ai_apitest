"""
AI 失败分析器
将失败的 StepTrace 喂给 LLM，输出根因分析和修复建议
"""
import json
from typing import Optional
from .client import LLMClient
from ..report.collector import StepTrace

SYSTEM_PROMPT = """你是一个资深的软件测试和故障诊断专家。
你的任务是分析 API 测试失败的原因，并给出可操作的修复建议。

分析规则：
1. 如果是 4xx 状态码，通常是请求参数或权限问题
2. 如果是 5xx 状态码，通常是服务端或下游服务问题
3. 如果响应体中有 error 信息，优先分析该信息
4. 如果连接失败或超时，判断是网络问题还是服务不可达
5. 如果断言值与实际值不同但接近（如拼写差异），可能是环境数据问题

请返回 JSON 格式：
{
  "category": "环境问题|数据问题|合约变更|用例问题|网络问题|未知",
  "summary": "一句话总结失败原因",
  "root_cause": "详细根因分析",
  "suggestion": "修复建议",
  "is_fixable": true/false,
  "confidence": 0.0-1.0
}"""


class FailureAnalyzer:
    """
    AI 失败分析器

    使用方式：
        analyzer = FailureAnalyzer(llm_client)
        analysis = analyzer.analyze(step_trace)
        print(analysis["summary"])
    """

    def __init__(self, llm_client: LLMClient = None):
        self.llm = llm_client or LLMClient()

    def analyze(self, trace: StepTrace) -> dict:
        """
        分析单个步骤的失败原因
        """
        # 构建分析上下文
        context = self._build_context(trace)

        # 如果 LLM 不可用，返回基于规则的分析
        if not self.llm.api_key:
            return self._rule_based_analysis(trace)

        resp = self.llm.chat_json(
            user_message=context,
            system_message=SYSTEM_PROMPT,
        )

        if "error" in resp:
            return self._rule_based_analysis(trace)

        return resp

    def analyze_suite_failures(self, report) -> list[dict]:
        """
        分析整个套件的失败用例，汇总根因
        """
        failed_steps = []
        for case in report.cases:
            if not case.passed:
                for step in case.steps:
                    if not step.passed:
                        failed_steps.append(step)

        if not failed_steps:
            return []

        results = []
        for step in failed_steps:
            analysis = self.analyze(step)
            analysis["step_name"] = step.name
            analysis["request_url"] = step.request_url
            results.append(analysis)

        return results

    def _build_context(self, trace: StepTrace) -> str:
        """构建发给 LLM 的分析上下文"""
        parts = []

        parts.append(f"步骤名称: {trace.name}")
        parts.append(f"请求: {trace.request_method} {trace.request_url}")
        parts.append(f"响应状态码: {trace.response_status}")

        if trace.response_body_summary:
            parts.append(f"响应体摘要: {trace.response_body_summary}")

        if trace.upstream_error:
            parts.append(f"上游错误信息: {trace.upstream_error}")

        if trace.error:
            parts.append(f"异常信息: {trace.error}")

        # 失败断言
        failed_assertions = [a for a in trace.assertions if not a["passed"]]
        if failed_assertions:
            parts.append("失败的断言:")
            for a in failed_assertions:
                parts.append(
                    f"  - {a.get('target')} {a.get('operator')} "
                    f"期望={a.get('expected')} 实际={a.get('actual')}"
                )

        return "\n".join(parts)

    def _rule_based_analysis(self, trace: StepTrace) -> dict:
        """基于规则的回退分析（LLM 不可用时）"""
        status = trace.response_status

        if status == 0:
            return {
                "category": "网络问题",
                "summary": "请求未能到达服务器",
                "root_cause": trace.error or "连接失败",
                "suggestion": "检查网络连通性和目标服务是否运行",
                "is_fixable": False,
                "confidence": 0.8,
            }

        if status == 401:
            return {
                "category": "数据问题",
                "summary": "认证失败，token 可能过期",
                "root_cause": "请求未携带有效认证信息",
                "suggestion": "检查登录步骤是否正确提取了 token，或 token 是否过期",
                "is_fixable": True,
                "confidence": 0.7,
            }

        if status == 404:
            return {
                "category": "用例问题",
                "summary": "请求的资源不存在",
                "root_cause": "URL 指向的资源不存在或已被删除",
                "suggestion": "检查 URL 路径和资源 ID 是否正确",
                "is_fixable": True,
                "confidence": 0.7,
            }

        if status >= 500:
            return {
                "category": "环境问题",
                "summary": f"服务端错误 ({status})",
                "root_cause": trace.upstream_error or "服务端内部异常",
                "suggestion": "检查服务端日志和下游服务状态",
                "is_fixable": False,
                "confidence": 0.6,
            }

        # 兜底
        return {
            "category": "未知",
            "summary": "需要进一步分析",
            "root_cause": "",
            "suggestion": "请查看完整日志",
            "is_fixable": False,
            "confidence": 0.3,
        }