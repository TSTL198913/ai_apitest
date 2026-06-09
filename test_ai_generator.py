"""验证 AI 用例生成器"""
import os
from ai_test.ai.client import LLMClient
from ai_test.ai.generator import TestCaseGenerator

os.environ["AITEST_LLM_PROVIDER"] = "deepseek"
os.environ["AITEST_LLM_API_KEY"] = "sk-5e5d625e3c7845959f8cc17c872a7169"

generator = TestCaseGenerator(LLMClient())

# 方式一：从自然语言描述生成
description = """
用户管理接口，包含以下 API：
1. GET /users - 获取用户列表，支持分页参数 page 和 limit
2. POST /users - 创建用户，请求体包含 name(必填,1-50字符) 和 email(必填,邮箱格式)
3. GET /users/{id} - 获取单个用户详情
Base URL 使用 {{base_url}}
"""

print("=== 正在生成测试用例 ===")
yaml_content = generator.generate_from_description(description)
print(yaml_content)

with open("generated_cases.yaml", "w", encoding="utf-8") as f:
    f.write(yaml_content)
print("已保存到 generated_cases.yaml")