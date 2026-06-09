# aitest

> 把 API 测试失败定位时间从 15 分钟降到 30 秒的 AI 增强框架

![tests](https://img.shields.io/badge/tests-139%20passed-green)
![python](https://img.shields.io/badge/python-3.11+-blue)
![license](https://img.shields.io/badge/license-MIT-orange)

---

## 架构

![](架构图占位-请用draw.io画一张)

## 技术栈

Python 3.11+ / pytest / httpx / Pydantic v2 / jsonpath-ng / DeepSeek API / YAML

## 快速开始

安装依赖后运行示例用例：
pip install -e .
python -m ai_test run examples/


设置 AI（可选）：
set AITEST_LLM_PROVIDER=deepseek
set AITEST_LLM_API_KEY=你的key


## 核心能力

### 1. 失败可解释

失败时自动收集请求快照、提取 trace_id、解析上游错误信息，将 MTTR 从 15 分钟降到 30 秒。

### 2. AI 用例生成

从自然语言描述或 OpenAPI spec 一键生成可执行的 YAML 用例。

### 3. AI 失败分析

将失败 trace 喂给 LLM，输出根因分类、修复建议和置信度标注。LLM 不可用时自动降级为规则引擎。

## 设计理念

- 失败时增强，成功时简洁
- AI 是增强不是替代
- 增量接入，不推倒重来

## 性能

139 个单元测试，全量执行 0.92 秒。

## Roadmap

- [x] 失败可解释引擎
- [x] AI 用例生成
- [x] AI 失败分析
- [ ] 用例自愈
- [ ] 流量录制回放