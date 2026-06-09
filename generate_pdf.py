from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import datetime

# 注册中文字体
pdfmetrics.registerFont(TTFont('SimSun', 'C:/Windows/Fonts/simsun.ttc'))
pdfmetrics.registerFont(TTFont('SimHei', 'C:/Windows/Fonts/simhei.ttf'))
pdfmetrics.registerFont(TTFont('SimKai', 'C:/Windows/Fonts/simkai.ttf'))

# 创建 PDF
doc = SimpleDocTemplate(
    r"D:\workspace\ai_apitest_v2\aitest_framework_development_log.pdf",
    pagesize=A4,
    rightMargin=20*mm,
    leftMargin=20*mm,
    topMargin=20*mm,
    bottomMargin=20*mm
)

# 样式定义
styles = getSampleStyleSheet()

title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontName='SimHei', fontSize=22, spaceAfter=12, alignment=TA_CENTER)
h1_style = ParagraphStyle('H1', parent=styles['Heading1'], fontName='SimHei', fontSize=16, spaceBefore=16, spaceAfter=8)
h2_style = ParagraphStyle('H2', parent=styles['Heading2'], fontName='SimHei', fontSize=13, spaceBefore=12, spaceAfter=6)
h3_style = ParagraphStyle('H3', parent=styles['Heading3'], fontName='SimHei', fontSize=11, spaceBefore=8, spaceAfter=4)
body_style = ParagraphStyle('Body', parent=styles['Normal'], fontName='SimSun', fontSize=9, leading=16, spaceAfter=6)
code_style = ParagraphStyle('Code', parent=styles['Code'], fontName='SimSun', fontSize=7.5, leading=10, backColor='#f5f5f5', borderPadding=6, spaceAfter=8)
note_style = ParagraphStyle('Note', parent=body_style, fontName='SimKai', fontSize=9, backColor='#fff3cd', borderPadding=6, leftIndent=10)

story = []

def add_title(text):
    story.append(Paragraph(text, title_style))
    story.append(Spacer(1, 6*mm))

def add_h1(text):
    story.append(Paragraph(text, h1_style))

def add_h2(text):
    story.append(Paragraph(text, h2_style))

def add_h3(text):
    story.append(Paragraph(text, h3_style))

def add_body(text):
    story.append(Paragraph(text, body_style))

def add_code(text):
    story.append(Preformatted(text, code_style))

def add_note(text):
    story.append(Paragraph(text, note_style))

def add_pagebreak():
    story.append(PageBreak())


# ============================================================
# 封面
# ============================================================
add_title("AI 增强的下一代 API 自动化测试框架")
add_body("开发日志与设计文档")
add_body(f"生成日期：{datetime.date.today().strftime('%Y年%m月%d日')}")
add_body("版本：v0.2.0（迭代一 + 迭代二完成）")
add_pagebreak()

# ============================================================
# 一、项目背景与目标
# ============================================================
add_h1("一、项目背景与目标")
add_h2("1.1 项目定位")
add_body("面向 AI 时代的下一代 API 自动化测试框架。不是简单的 pytest 封装，而是从真实测试痛点出发，融合 AI 能力的工程化测试解决方案。")

add_h2("1.2 解决的三个核心痛点")
add_body("痛点一：用例腐烂 —— 接口迭代后旧用例无人维护，自动化全红。本质是用例和接口定义脱节。")
add_body("痛点二：失败分析耗时 —— CI 挂了花 15 分钟翻 traceback 定位到一个下游超时。框架应直接告诉你是下游超时。")
add_body("痛点三：编写用例门槛高 —— 业务测试人员不会写代码，开发不想写测试。框架应支持自然语言生成用例。")

add_h2("1.3 设计原则")
add_body("1. 约定优于配置：默认行为覆盖 80% 场景")
add_body("2. 失败可解释：每次失败必须输出人类可读的原因")
add_body("3. 可观测：不仅告诉你 pass/fail，还展示执行耗时、调用链路")
add_body("4. AI 是增强而非替代：AI 给建议，人工做决策")

add_pagebreak()

# ============================================================
# 二、迭代一：核心引擎搭建
# ============================================================
add_h1("二、迭代一：核心引擎搭建")
add_h2("2.1 目标")
add_body("搭建最小可运行骨架，验证核心架构设计。覆盖：HTTP 模型层、断言引擎、数据驱动、变量解析、执行器、报告收集。")

add_h2("2.2 技术栈")
add_body("语言：Python 3.11+，全类型注解")
add_body("测试引擎：pytest")
add_body("数据模型：Pydantic v2")
add_body("HTTP 客户端：httpx")
add_body("用例格式：YAML + Pydantic Schema 校验")
add_body("报告：结构化 StepTrace + CLI 彩色输出")

add_h2("2.3 架构设计")
add_body("分层架构：")
add_body("  - 数据层（data/）：YAML 加载、Pydantic 模型校验、变量解析")
add_body("  - 网络层（http/）：HttpRequest/HttpResponse 模型、httpx 客户端封装")
add_body("  - 断言层（assertion/）：分层断言引擎（协议层/结构层/业务层）")
add_body("  - 执行层（engine/）：用例调度、上下文管理、变量作用域")
add_body("  - 报告层（report/）：StepTrace 结构化收集、脱敏、摘要")

add_h2("2.4 项目目录结构")
add_code("""aitest/
├── aitest/                  # 框架源码
│   ├── engine/              # 执行引擎（runner.py, context.py）
│   ├── http/                # HTTP 客户端（client.py, models.py）
│   ├── assertion/           # 断言引擎（engine.py, models.py）
│   ├── data/                # 数据驱动（loader.py, models.py, validator.py）
│   ├── report/              # 报告收集（collector.py）
│   ├── ai/                  # AI 模块（迭代三实现）
│   └── cli.py               # 命令行入口
├── tests/                   # 单元测试（129 个测试用例）
├── examples/testcases/      # 示例用例
└── pyproject.toml""")

add_h2("2.5 关键设计决策")
add_h3("决策一：用例定义用 YAML + Pydantic 双重校验")
add_body("用户写 YAML 时 Pydantic 提供 IDE 提示。框架启动时先校验所有用例 schema，不用等到执行时才发现配置错误。这体现'合约测试'思想——用例本身就是一份可执行的接口合约。")

add_h3("决策二：断言引擎分层")
add_body("协议层断言（状态码、响应头）→ 结构层断言（JSON Schema）→ 业务层断言（字段值）。每层失败给出不同粒度的信息，直接对应测试金字塔三层。")

add_h3("决策三：变量作用域栈")
add_body("采用作用域栈实现变量优先级：提取变量 > 用例变量 > 套件变量 > 全局变量。使用 VariableResolver 递归解析，支持嵌套结构和模板语法。")

add_h2("2.6 测试覆盖")
add_body("迭代一完成 129 个单元测试，覆盖：HTTP 模型（请求/响应序列化、类型校验、边界条件）、HTTP 客户端（成功/超时/连接失败/异常处理）、断言引擎（所有运算符、jsonpath、状态码含义）、数据模型（TestCase/TestSuite 校验、ExtractRule）、YAML 加载器（合法/非法/目录加载）、变量解析器（作用域、优先级、多层嵌套）、执行上下文、用例执行器（单步/多步/变量传递/钩子）、报告收集器")

add_pagebreak()

# ============================================================
# 三、迭代二：失败可解释 + 可观测性
# ============================================================
add_h1("三、迭代二：失败可解释 + 可观测性")
add_h2("3.1 目标")
add_body("让每次失败都能在 30 秒内定位根因，而不是花 15 分钟翻 traceback。核心思路：失败时增强信息密度，成功时保持简洁。")

add_h2("3.2 三层设计")
add_body("第一层「快照」：失败时展示完整请求 URL、方法、响应状态、响应体摘要（大数组自动截断，不炸屏）")
add_body("第二层「翻译」：HTTP 状态码 → 人类语言（500 → 服务器内部错误），5xx/4xx 自动附排查建议")
add_body("第三层「关联」：自动提取 trace_id、上游 error 信息，支持分布式链路追踪关联")

add_h2("3.3 实现的关键能力")

add_h3("3.3.1 响应体智能摘要")
add_body("空对象显示 '(空对象 {})'，空数组显示 '(空数组 [])'。有 error 字段优先展示，否则展示前 3 个 key 和值摘要。数组展示项数和首项预览。超过限制自动截断并标注 '[已截断]'。")

add_h3("3.3.2 HTTP 状态码可解释")
add_body("每个状态码映射人类可读含义。5xx 给出排查建议（500→检查服务端日志、502→检查上游服务、503→检查容器状态、504→检查慢查询）。4xx 给出排查建议（401→检查 token 过期、403→检查权限配置、404→检查 URL 是否正确）。")

add_h3("3.3.3 Trace ID 自动提取")
add_body("支持从响应头提取：x-trace-id、x-request-id、x-b3-traceid、x-otel-trace-id、x-datadog-trace-id、traceparent。也支持从响应体提取 trace_id/traceId/request_id 字段。大小写不敏感匹配。")

add_h3("3.3.4 上游错误提取")
add_body("解析响应体中的 error 字段，支持字符串和对象格式。对象格式自动提取 service、message、code 字段，拼成可读的 '上游服务: xxx | 原因: xxx | 错误码: xxx'。")

add_h3("3.3.5 请求头自动脱敏")
add_body("Authorization、Cookie、X-API-Key 等敏感 header 自动截断为前 10 字符 + ***，防止 token 泄露到日志和报告。")

add_h3("3.3.6 变量传递可观测")
add_body("多步骤场景中，通过的提取步骤展示 📤 提取了什么变量，失败步骤可以直接看到前一步的提取结果。")

add_h3("3.3.7 断言规则中模板变量解析")
add_body("断言的 expected 字段支持 {{variable}} 模板语法，在断言执行前自动解析。步骤间变量传递后，后续断言的期望值可以引用前一步提取的变量。")

add_h3("3.3.8 完整 jsonpath 支持")
add_body("引入 jsonpath-ng 库，支持 $.key.subkey、$[0].name、$.users[*].name 等完整语法，替代手写简化版解析器。")

add_h2("3.4 失败输出示例")
add_code("""❌ [404 资源不存在] (1020ms)
❌ GET https://jsonplaceholder.typicode.com/posts/99999 (1020ms)
   📡 响应状态: 404
   📄 响应摘要: 空对象 {}
   ❌ 期望 200(请求成功)，实际 404(资源不存在)
💡 建议: 检查 URL 是否正确，资源是否已被清理""")

add_code("""❌ [JSON 字段值不匹配] (915ms)
❌ GET https://jsonplaceholder.typicode.com/users/1 (915ms)
   📡 响应状态: 200
   📄 响应摘要: id=1, name=Leanne Graham, username=Bret
   ❌ 期望等于 错误的名字，实际 Leanne Graham
   ❌ 期望包含 @gmail.com，实际 Sincere@april.biz""")

add_code("""❌ [多步骤-变量传递并断言失败] (1661ms)
✅ GET https://.../users/1 (798ms)
   📤 user_name = Leanne Graham
   📤 user_email = Sincere@april.biz
❌ GET https://.../users (863ms)
   📡 响应状态: 200
   📄 响应摘要: (数组，10项) 首项: id=1, name=Leanne Graham
   ❌ 期望等于 Leanne Graham_wrong，实际 Leanne Graham""")

add_pagebreak()

# ============================================================
# 四、测试用例体系
# ============================================================
add_h1("四、测试用例体系")
add_h2("4.1 冒烟测试（smoke_scenarios.yaml）")
add_body("健康检查-获取所有资源：验证 posts/users/comments 三个核心接口")
add_body("CRUD 完整流程：CREATE → READ → UPDATE → DELETE 四步，含变量提取和传递")
add_body("响应头提取验证：验证 Content-Type header 断言，大小写不敏感")

add_h2("4.2 失败场景（error_scenarios.yaml）")
add_body("404 资源不存在：验证 404 状态码的可解释输出")
add_body("500 服务器错误：POST 无效数据触发服务端错误")
add_body("响应时间超时：设 10ms 阈值，必然触发失败，验证耗时展示")
add_body("JSON 字段不存在：断言不存在的 jsonpath，验证空值提示")
add_body("JSON 字段值不匹配：错误期望值，验证期望 vs 实际对比")
add_body("响应头断言：验证 header 断言的大小写不敏感")
add_body("数组断言：验证大数组截断展示")
add_body("请求体包含断言：POST 后验证返回字段")
add_body("多步骤变量传递：提取 user_name 后第二步断言故意用错误值")

add_h2("4.3 边界场景（boundary_scenarios.yaml）")
add_body("空请求体、超大分页、特殊字符、类型不匹配、多种断言运算符组合、不存在域名连接失败")

add_pagebreak()

# ============================================================
# 五、技术亮点总结
# ============================================================
add_h1("五、技术亮点总结（面试可用）")
add_body("1. 「失败可解释」理念：不是简单的 assert，而是分层断言 + 自动上下文收集 + 人类可读错误消息，把 MTTR 从 15 分钟降到 30 秒")
add_body("2. 合约测试思想：用例 YAML + Pydantic Schema 双重校验，用例本身就是可执行的接口合约")
add_body("3. 变量作用域栈：提取变量 > 用例变量 > 套件变量 > 全局变量，支持模板语法和递归解析")
add_body("4. 请求头自动脱敏：敏感信息不泄露到日志和报告，满足安全合规要求")
add_body("5. 分层断言引擎：协议层 / 结构层 / 业务层，每层给出不同粒度的失败信息")
add_body("6. 分布式链路追踪集成：自动提取 trace_id，关联 Jaeger/Zipkin 调用链")
add_body("7. 完整 jsonpath 支持：基于 jsonpath-ng，支持数组索引、通配符、过滤表达式")
add_body("8. 129 个单元测试：从迭代一就保证完整测试覆盖，体现工程素养")

add_pagebreak()

# ============================================================
# 六、迭代三规划
# ============================================================
add_h1("六、迭代三规划：AI 深度集成")
add_h2("6.1 三个核心能力")
add_body("1. AI 用例生成：输入 OpenAPI/Swagger spec，自动生成 pytest 用例 YAML（含正常、边界、异常场景）")
add_body("2. AI 失败分析：把失败 trace（请求/响应/断言结果/异常）喂给 LLM，输出根因分析和修复建议")
add_body("3. AI 用例自愈：接口变更后自动检测，生成修复方案，人工确认后一键更新")

add_h2("6.2 设计原则")
add_body("AI 是增强而非替代：每一步都可人工干预和确认")
add_body("LLM 输出结构化 JSON，框架解析后展示，而非直接执行")
add_body("支持多模型切换：OpenAI / 智谱 / DeepSeek / 通义千问")

add_h2("6.3 迭代三目录规划")
add_code("""aitest/ai/
├── __init__.py
├── generator.py     # AI 用例生成器
├── analyzer.py      # AI 失败分析器
├── healer.py        # AI 用例自愈
└── client.py        # LLM 客户端封装（支持多模型）""")

# 生成 PDF
doc.build(story)
print("PDF 生成成功：D:\\workspace\\ai_apitest_v2\\aitest_framework_development_log.pdf")