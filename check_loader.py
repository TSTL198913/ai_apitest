"""验证 loader 是否正确"""
import tempfile
import yaml
from pathlib import Path
from ai_test.data.loader import YamlLoader, CaseLoadError
from ai_test.data.models import TestSuite

# 创建临时目录和非法 YAML
temp_dir = tempfile.mkdtemp()
bad_file = Path(temp_dir) / "bad.yaml"
bad_content = {"name": "无 test_cases 的套件"}
with open(bad_file, "w") as f:
    yaml.dump(bad_content, f)

loader = YamlLoader()

# 直接测试 Pydantic 校验
print("=== 直接测试 Pydantic 校验 ===")
try:
    suite = TestSuite(**bad_content)
    print("❌ TestSuite 创建成功 - 不应该成功")
except BaseException as e:
    print(f"捕获到异常类型: {type(e).__name__}")
    print(f"异常内容: {e}")
    print(f"是否是 Exception 的子类: {isinstance(e, Exception)}")

print()
print("=== 测试 loader.load_suite ===")
try:
    loader.load_suite(str(bad_file))
    print("❌ 没有抛出异常 - 有问题！")
except CaseLoadError as e:
    print(f"✅ 正确抛出 CaseLoadError")
except BaseException as e:
    print(f"❌ 抛出了其他异常: {type(e).__name__}")
    print(f"   内容: {e}")