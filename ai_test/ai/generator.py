"""
AI 用例生成器
输入 OpenAPI/Swagger spec 或自然语言描述，自动生成测试用例 YAML
"""
import json
import yaml
from typing import Optional
from .client import LLMClient


class TestCaseGenerator:
    """
    AI 测试用例生成器

    使用方式：
        generator = TestCaseGenerator(llm_client)
        yaml_content = generator.generate_from_description("接口描述")
        generator.save_to_file(yaml_content, "cases.yaml")
    """

    def __init__(self, llm_client: LLMClient = None):
        self.llm = llm_client or LLMClient()

    def generate_from_openapi(self, spec: dict, focus_paths: list[str] = None) -> str:
        """从 OpenAPI spec 生成测试用例 YAML"""
        api_info = self._extract_api_info(spec, focus_paths)
        prompt = f"""请根据以下接口定义生成测试用例 YAML：

{api_info}

要求：
- 每个接口至少生成 3 个场景：正常、边界、异常
- 断言包含 status_code 和关键字段
- 使用 {{base_url}} 作为基础 URL
- 直接返回 YAML，不要用代码块包裹"""

        return self._call_and_parse(prompt)

    def generate_from_curl(self, curl_command: str) -> str:
        """从 curl 命令生成测试用例 YAML"""
        prompt = f"""请根据以下 curl 命令生成测试用例 YAML：
{curl_command}

text

要求：
- 包含正常、边界、异常场景
- 断言包含 status_code 和关键字段
- 使用 {{base_url}} 作为基础 URL
- 直接返回 YAML，不要用代码块包裹"""

        return self._call_and_parse(prompt)

    def generate_from_description(self, description: str) -> str:
        """从自然语言描述生成测试用例 YAML"""
        prompt = f"""请根据以下接口描述生成测试用例 YAML：

{description}

要求：
- 每个接口至少生成 3 个场景：正常、边界、异常
- 断言包含 status_code 和关键字段
- 有依赖关系的接口使用 extract 提取变量
- 使用 {{{{base_url}}}} 作为基础 URL
- 直接返回 YAML，不要用代码块包裹"""

        return self._call_and_parse(prompt)

    def save_to_file(self, yaml_content: str, filepath: str):
        """保存生成的用例到文件"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(yaml_content)
        print(f"用例已保存到: {filepath}")

    def _call_and_parse(self, prompt: str) -> str:
        """调用 LLM 并解析返回的 YAML"""
        resp = self.llm.chat(
            user_message=prompt,
            # system_message="你是一个专业的 API 测试工程师。请直接返回 YAML 格式的测试用例，不要用代码块包裹。",
            system_message="""你是一个专业的 API 测试工程师。请直接返回 YAML 格式的测试用例。

        必须严格按以下格式输出：

        name: 测试套件名称
        description: 套件描述
        config:
          base_url: "{{base_url}}"
        test_cases:
          - name: 用例名称
            description: 用例描述
            tags:
              - smoke
            steps:
              - name: 步骤名称
                method: GET
                url: "{{base_url}}/users"
                headers:
                  Content-Type: application/json
                json_body:
                  name: 张三
                assertions:
                  - target: status_code
                    operator: eq
                    expected: 200
                    description: 状态码应为200
                  - target: json_body
                    path: $.name
                    operator: eq
                    expected: 张三
                extract:
                  - name: user_id
                    target: json_body
                    path: $.id

        支持的 operator: eq, ne, gt, lt, gte, lte, contains, matches, exists, not_exists, is_null, is_not_null
        支持的 target: status_code, json_body, header, response_time, text_body

        重要：直接返回 YAML，不要用代码块包裹。
        注意：
            - query 参数用 params 字段，不是 query_params
            - params 的值用引号括起来，如 page: "1"
            - URL 中的路径参数直接拼在 url 里，如 /users/{{user_id}}
            - 不要在 YAML 里使用 Python 表达式
            - 你是一个专业的 API 测试工程师。请直接返回 YAML 格式的测试用例
        """,
            temperature=0.3,
            max_tokens=4096,
        )

        if not resp.success:
            return f"# 生成失败: {resp.error}"

        content = resp.content.strip()

        # 去掉可能的 ```yaml ... ``` 包裹
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[-1].strip() == "```":
                content = "\n".join(lines[1:-1])
            else:
                content = "\n".join(lines[1:])
            content = content.strip()

        # 验证是合法 YAML
        try:
            yaml.safe_load(content)
        except yaml.YAMLError as e:
            with open("llm_debug_response.txt", "w", encoding="utf-8") as f:
                f.write(resp.content)
            return f"# 生成失败: YAML 解析错误: {e}\n# 原始响应已保存到 llm_debug_response.txt"

        return content

    def _extract_api_info(self, spec: dict, focus_paths: list[str] = None) -> str:
        """从 OpenAPI spec 提取接口摘要"""
        lines = []
        title = spec.get("info", {}).get("title", "未知服务")
        version = spec.get("info", {}).get("version", "")
        lines.append(f"服务: {title} ({version})")
        lines.append("")

        for path, methods in spec.get("paths", {}).items():
            if focus_paths and path not in focus_paths:
                continue
            for method, details in methods.items():
                if method.upper() not in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                    continue
                lines.append(f"{method.upper()} {path} - {details.get('summary', '')}")
                params = details.get("parameters", [])
                if params:
                    for p in params[:5]:
                        required = "必填" if p.get("required") else "选填"
                        lines.append(f"  参数: {p['name']} ({required})")
                lines.append("")

        return "\n".join(lines) if lines else json.dumps(spec, ensure_ascii=False)[:3000]