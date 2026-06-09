"""
命令行入口
"""
import sys
from pathlib import Path
from datetime import datetime
from .data.loader import YamlLoader
from .engine.runner import TestRunner
from .report.collector import ReportCollector

import json


def cmd_analyze(report_file: str):
    """AI 分析测试报告"""
    try:
        from .ai.client import LLMClient
        from .ai.analyzer import FailureAnalyzer
    except ImportError:
        print("❌ AI 模块未安装，请设置 AITEST_LLM_API_KEY 环境变量")
        return

    import json
    with open(report_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    analyzer = FailureAnalyzer(LLMClient())

    for suite in data.get("suites", []):
        if suite["failed"] == 0:
            print(f"✅ {suite['name']}: 全部通过，无需分析")
            continue

        print(f"\n🔍 分析套件: {suite['name']} ({suite['failed']} 个失败)")
        print("=" * 50)

        for case in suite["cases"]:
            for step in case["steps"]:
                if not step["passed"]:
                    # 构造 StepTrace
                    from ai_test.report.collector import StepTrace
                    trace = StepTrace(
                        name=step["name"],
                        passed=False,
                        duration_ms=step["duration_ms"],
                        request_method=step.get("request_method", ""),
                        request_url=step.get("request_url", ""),
                        response_status=step.get("response_status", 0),
                        response_body_summary=step.get("response_body_summary", ""),
                        upstream_error=step.get("upstream_error", ""),
                        error=step.get("error", ""),
                    )
                    trace.assertions = step.get("assertions", [])

                    print(f"\n❌ 步骤: {trace.name}")
                    print(f"   {trace.request_method} {trace.request_url}")

                    result = analyzer.analyze(trace)
                    print(f"   🏷️  分类: {result.get('category', '未知')}")
                    print(f"   📝 摘要: {result.get('summary', '')}")
                    print(f"   💡 建议: {result.get('suggestion', '')}")
                    print(f"   📊 置信度: {result.get('confidence', 0)}")


def cmd_generate(source_type: str, source: str, output: str = "generated_cases.yaml"):
    """AI 生成测试用例"""
    try:
        from .ai.client import LLMClient
        from .ai.generator import TestCaseGenerator
    except ImportError:
        print("❌ AI 模块未安装，请设置 AITEST_LLM_API_KEY 环境变量")
        return

    generator = TestCaseGenerator(LLMClient())
    print("🤖 AI 正在生成测试用例...\n")

    if source_type == "desc":
        yaml_content = generator.generate_from_description(source)
    elif source_type == "curl":
        yaml_content = generator.generate_from_curl(source)
    elif source_type == "openapi":
        import json
        with open(source, 'r', encoding='utf-8') as f:
            spec = json.load(f)
        yaml_content = generator.generate_from_openapi(spec)
    else:
        print(f"❌ 不支持的类型: {source_type}，可选: desc, curl, openapi")
        return

    generator.save_to_file(yaml_content, output)
    print(yaml_content[:500])


def main():
    """CLI 主函数"""
    if len(sys.argv) < 2:
        print("用法:")
        print("  python -m aitest run <用例文件或目录>        运行测试")
        print("  python -m aitest generate desc <描述>        AI 生成用例")
        print("  python -m aitest generate curl <curl命令>   从 curl 生成")
        print("  python -m aitest generate openapi <spec>    从 OpenAPI 生成")
        print("  python -m aitest analyze <report.json>      AI 分析失败")
        sys.exit(1)

    command = sys.argv[1]

    if command == "run":
        _cmd_run(sys.argv[2:])
    elif command == "generate":
        if len(sys.argv) < 4:
            print("用法: python -m aitest generate <desc|curl|openapi> <内容|文件> [输出文件]")
            sys.exit(1)
        source_type = sys.argv[2]
        source = sys.argv[3]
        # output = sys.argv[4] if len(sys.argv) > 4 else "generated_cases.yaml"

        default_name = f"generated_cases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"
        output = sys.argv[4] if len(sys.argv) > 4 else default_name
        cmd_generate(source_type, source, output)
    elif command == "analyze":
        if len(sys.argv) < 3:
            print("用法: python -m aitest analyze <report.json>")
            sys.exit(1)
        cmd_analyze(sys.argv[2])
    else:
        print(f"❌ 未知命令: {command}")
        sys.exit(1)


def _cmd_run(args):
    """运行测试"""
    # 解析参数
    report_json_path = None
    test_path = None

    i = 0
    while i < len(args):
        if args[i] == "--report-json" and i + 1 < len(args):
            report_json_path = args[i + 1]
            i += 2
        elif not test_path:
            test_path = args[i]
            i += 1
        else:
            i += 1

    if not test_path:
        print("用法: python -m aitest run <用例文件或目录> [--report-json <path>]")
        sys.exit(1)

    loader = YamlLoader()
    runner = TestRunner()
    collector = ReportCollector()

    yaml_path = Path(test_path)
    if yaml_path.is_dir():
        try:
            suites = loader.load_all_in_dir(str(yaml_path))
        except Exception as e:
            print(f"❌ 加载用例失败: {e}")
            sys.exit(1)
    else:
        try:
            suites = [loader.load_suite(str(yaml_path))]
        except Exception as e:
            print(f"❌ 加载用例失败: {e}")
            sys.exit(1)

    all_passed = True
    all_reports = []

    for suite in suites:
        print(f"\n{'=' * 70}")
        print(f"  📋 测试套件: {suite.name}")
        print(f"{'=' * 70}")

        results = runner.run_suite(suite)
        report = collector.collect(suite.name, results)
        all_reports.append(report)

        for case in report.cases:
            status_icon = "✅" if case.passed else "❌"
            print(f"\n  {status_icon} [{case.name}] ({case.duration_ms:.0f}ms)")

            for step in case.steps:
                step_icon = "  ✅" if step.passed else "  ❌"
                url_display = step.request_url if step.request_url else step.name
                method = step.request_method or ""
                print(f"{step_icon} {method} {url_display} ({step.duration_ms:.0f}ms)")

                if step.passed and step.extracted_vars:
                    for var_name, var_value in step.extracted_vars.items():
                        val_str = str(var_value)
                        if len(val_str) > 60:
                            val_str = val_str[:60] + "..."
                        print(f"     📤 {var_name} = {val_str}")

                if not step.passed:
                    if step.response_status:
                        print(f"     📡 响应状态: {step.response_status}")
                    if step.response_body_summary:
                        print(f"     📄 响应摘要: {step.response_body_summary}")
                    if step.trace_id:
                        print(f"     🔗 Trace ID: {step.trace_id}")
                    if step.upstream_error:
                        print(f"     ⚠️  上游错误: {step.upstream_error}")

                    for assertion in step.assertions:
                        if not assertion["passed"]:
                            print(f"     ❌ {assertion['message']}")

                    if step.error:
                        print(f"     💥 异常: {step.error}")

            if not case.passed:
                all_passed = False

        summary_icon = "✅" if report.failed == 0 else "❌"
        print(f"\n  {summary_icon} 结果: {report.passed}/{report.total} 通过, "
              f"{report.failed}/{report.total} 失败, "
              f"耗时 {report.duration_ms:.0f}ms")

    # 输出 JSON 报告
    if report_json_path:
        json_data = _reports_to_json(all_reports)
        with open(report_json_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        print(f"\n📊 JSON 报告已保存到: {report_json_path}")

    sys.exit(0 if all_passed else 1)


def _reports_to_json(reports) -> dict:
    """将报告列表转为可序列化的 JSON"""
    suites_data = []
    for report in reports:
        cases_data = []
        for case in report.cases:
            steps_data = []
            for step in case.steps:
                steps_data.append({
                    "name": step.name,
                    "passed": step.passed,
                    "duration_ms": step.duration_ms,
                    "request_method": step.request_method,
                    "request_url": step.request_url,
                    "response_status": step.response_status,
                    "response_body_summary": step.response_body_summary,
                    "trace_id": step.trace_id,
                    "upstream_error": step.upstream_error,
                    "error": step.error,
                    "assertions": step.assertions,
                    "extracted_vars": step.extracted_vars,
                })
            cases_data.append({
                "name": case.name,
                "passed": case.passed,
                "duration_ms": case.duration_ms,
                "steps": steps_data,
            })
        suites_data.append({
            "name": report.name,
            "total": report.total,
            "passed": report.passed,
            "failed": report.failed,
            "duration_ms": report.duration_ms,
            "cases": cases_data,
        })
    return {"suites": suites_data}


if __name__ == "__main__":
    main()
