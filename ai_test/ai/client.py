"""
LLM 客户端封装
支持 OpenAI / 智谱 / DeepSeek，统一接口
"""
import json
import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class LLMResponse:
    """LLM 返回结果"""
    content: str
    model: str
    tokens_used: int
    success: bool
    error: str = ""


class LLMClient:
    """
    多模型 LLM 客户端

    支持的模型：
    - OpenAI: gpt-4o, gpt-4o-mini
    - 智谱: glm-4-flash
    - DeepSeek: deepseek-chat

    使用方式：
        client = LLMClient(provider="openai", api_key="sk-xxx")
        resp = client.chat("你好")

    或通过环境变量：
        export AITEST_LLM_PROVIDER=openai
        export AITEST_LLM_API_KEY=sk-xxx
        client = LLMClient()  # 自动读取环境变量
    """

    def __init__(
            self,
            provider: str = None,
            api_key: str = None,
            base_url: str = None,
            model: str = None,
    ):
        self.provider = provider or os.getenv("AITEST_LLM_PROVIDER", "openai")
        self.api_key = api_key or os.getenv("AITEST_LLM_API_KEY", "")
        self.model = model or os.getenv("AITEST_LLM_MODEL", "")
        self.base_url = base_url or os.getenv("AITEST_LLM_BASE_URL", "")

        if not self.api_key:
            raise ValueError(
                "请设置 AITEST_LLM_API_KEY 环境变量或传入 api_key 参数"
            )

        # 自动选择默认模型
        if not self.model:
            self.model = self._default_model()

        if not self.base_url:
            self.base_url = self._default_base_url()

        # 尝试导入 openai
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        except ImportError:
            raise ImportError("请安装 openai: pip install openai")

    def _default_model(self) -> str:
        defaults = {
            "openai": "gpt-4o-mini",
            "zhipu": "glm-4-flash",
            "deepseek": "deepseek-chat",
        }
        return defaults.get(self.provider, "gpt-4o-mini")

    def _default_base_url(self) -> str:
        defaults = {
            "openai": "https://api.openai.com/v1",
            "zhipu": "https://open.bigmodel.cn/api/paas/v4",
            "deepseek": "https://api.deepseek.com/v1",
        }
        return defaults.get(self.provider, "https://api.openai.com/v1")

    def chat(
            self,
            user_message: str,
            system_message: str = "你是一个专业的软件测试专家。",
            temperature: float = 0.3,
            max_tokens: int = 2000,
    ) -> LLMResponse:
        """
        发送对话请求
        """
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return LLMResponse(
                content=response.choices[0].message.content,
                model=self.model,
                tokens_used=response.usage.total_tokens if response.usage else 0,
                success=True,
            )
        except Exception as e:
            return LLMResponse(
                content="",
                model=self.model,
                tokens_used=0,
                success=False,
                error=str(e),
            )

    def chat_json(
        self,
        user_message: str,
        system_message: str = "你是一个专业的软件测试专家。请只返回 JSON 格式，不要包含其他内容。",
        temperature: float = 0.1,
        max_tokens: int = 4096
    ) -> dict:
        """
        发送请求并解析 JSON 响应，自动修复常见格式问题
        """
        resp = self.chat(
            user_message=user_message,
            system_message=system_message,
            temperature=temperature,
            max_tokens=max_tokens
        )
        if not resp.success:
            return {"error": resp.error, "raw": ""}

        content = resp.content.strip()

        # 处理 ```json ... ``` 包裹
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[-1].strip() == "```":
                content = "\n".join(lines[1:-1])
            else:
                content = "\n".join(lines[1:])
            content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            try:
                fixed = self._fix_json(content)
                return json.loads(fixed)
            except json.JSONDecodeError as e:
                with open("llm_debug_response.txt", "w", encoding="utf-8") as f:
                    f.write(content)
                return {
                    "error": f"JSON 解析失败: {str(e)}",
                    "raw": content[:500],
                }

    def _fix_json(self, content: str) -> str:
        """修复 LLM 返回 JSON 的常见格式问题"""
        import re

        # 去掉尾随逗号
        content = re.sub(r',\s*}', '}', content)
        content = re.sub(r',\s*\]', ']', content)

        return content