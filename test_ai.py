"""验证 AI 模块"""
import os
from ai_test.ai.client import LLMClient

# 设置你的 API key（任选一个）
# os.environ["AITEST_LLM_PROVIDER"] = "openai"
# os.environ["AITEST_LLM_API_KEY"] = "sk-xxx"

# 或者用 DeepSeek（便宜）
os.environ["AITEST_LLM_PROVIDER"] = "deepseek"
os.environ["AITEST_LLM_API_KEY"] = "sk-5e5d625e3c7845959f8cc17c872a7169"
# github_token = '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'
# [Environment]::SetEnvironmentVariable("AITEST_LLM_API_KEY", "sk-5e5d625e3c7845959f8cc17c872a7169", "User")
client = LLMClient()
resp = client.chat("请用一句话介绍什么是 API 自动化测试")
print(f"成功: {resp.success}")
print(f"模型: {resp.model}")
print(f"Token: {resp.tokens_used}")
print(f"回复: {resp.content}")