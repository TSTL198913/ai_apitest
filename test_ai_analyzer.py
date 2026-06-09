"""验证 AI 失败分析器"""
import os
from ai_test.ai.client import LLMClient
from ai_test.ai.analyzer import FailureAnalyzer
from ai_test.report.collector import StepTrace

os.environ["AITEST_LLM_PROVIDER"] = "deepseek"
os.environ["AITEST_LLM_API_KEY"] = "sk-5e5d625e3c7845959f8cc17c872a7169"

# 构造一个模拟的失败步骤
trace = StepTrace(
    name="GET 用户订单列表",
    passed=False,
    duration_ms=2300.0,
    request_method="GET",
    request_url="https://api.example.com/orders?user_id=123",
    response_status=502,
    response_body_summary="error=upstream timeout, service=order-db",
    upstream_error="上游服务: order-db | 原因: connection timeout",
)
trace.assertions = [
    {
        "target": "status_code",
        "operator": "eq",
        "passed": False,
        "expected": 200,
        "actual": 502,
        "message": "期望 200(请求成功)，实际 502(网关错误)"
    }
]

analyzer = FailureAnalyzer(LLMClient())
result = analyzer.analyze(trace)

print("=== AI 失败分析结果 ===")
print(f"分类: {result.get('category')}")
print(f"摘要: {result.get('summary')}")
print(f"根因: {result.get('root_cause')}")
print(f"建议: {result.get('suggestion')}")
print(f"可修复: {result.get('is_fixable')}")
print(f"置信度: {result.get('confidence')}")