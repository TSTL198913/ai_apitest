"""
YAML 加载器测试
测试从文件加载用例、文件不存在、格式错误等场景
"""
import pytest
import tempfile
import yaml
from pathlib import Path
from ai_test.data.loader import YamlLoader, CaseLoadError


class TestYamlLoader:

    def setup_method(self):
        self.loader = YamlLoader()
        self.temp_dir = tempfile.mkdtemp()

    def _create_yaml_file(self, filename: str, content: dict) -> str:
        """创建临时 YAML 文件"""
        filepath = Path(self.temp_dir) / filename
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(content, f, allow_unicode=True)
        return str(filepath)

    def test_load_valid_suite(self):
        """加载合法套件"""
        content = {
            "name": "测试套件",
            "config": {"base_url": "https://api.example.com"},
            "test_cases": [
                {
                    "name": "用例1",
                    "steps": [
                        {
                            "name": "GET请求",
                            "method": "GET",
                            "url": "{{base_url}}/users",
                            "assertions": [
                                {"target": "status_code", "operator": "eq", "expected": 200}
                            ]
                        }
                    ]
                }
            ]
        }
        filepath = self._create_yaml_file("suite.yaml", content)
        suite = self.loader.load_suite(filepath)

        assert suite.name == "测试套件"
        assert suite.config["base_url"] == "https://api.example.com"
        assert len(suite.test_cases) == 1
        assert suite.test_cases[0].name == "用例1"

    def test_load_suite_with_multiple_cases(self):
        """加载包含多个用例的套件"""
        content = {
            "name": "多用例套件",
            "test_cases": [
                {
                    "name": f"用例{i}",
                    "steps": [{"name": "步骤", "method": "GET", "url": "https://example.com"}]
                }
                for i in range(5)
            ]
        }
        filepath = self._create_yaml_file("multi.yaml", content)
        suite = self.loader.load_suite(filepath)

        assert len(suite.test_cases) == 5

    def test_file_not_found(self):
        """文件不存在时应该抛出异常"""
        with pytest.raises(FileNotFoundError):
            self.loader.load_suite("/nonexistent/path.yaml")

    # def test_invalid_yaml_format(self):
    #     """格式不符合模型时应该抛出 CaseLoadError"""
    #     content = {
    #         "name": "无效套件",
    #         # 缺少 test_cases 字段
    #     }
    #     filepath = self._create_yaml_file("invalid.yaml", content)
    #
    #     with pytest.raises(CaseLoadError) as exc:
    #         self.loader.load_suite(filepath)
    #     assert "test_cases" in str(exc.value)

    def test_invalid_yaml_format(self):
        """格式不符合模型时应该抛出 CaseLoadError"""
        content = {
            "name": "无效套件",
            # 缺少 test_cases 字段
        }
        filepath = self._create_yaml_file("invalid.yaml", content)

        with pytest.raises(CaseLoadError) as exc:
            self.loader.load_suite(filepath)
        # Pydantic v2 的错误信息包含 "Value error" 和具体描述
        assert "测试套件必须至少包含一个用例" in str(exc.value)

    def test_malformed_yaml_file(self):
        """畸形的 YAML 文件"""
        filepath = Path(self.temp_dir) / "bad.yaml"
        filepath.write_text("this: [is: broken: yaml", encoding="utf-8")

        with pytest.raises(Exception):
            self.loader.load_suite(str(filepath))

    def test_load_all_in_empty_dir(self):
        """加载空目录"""
        empty_dir = tempfile.mkdtemp()
        suites = self.loader.load_all_in_dir(empty_dir)
        assert suites == []

    def test_load_all_in_dir_with_files(self):
        """加载包含多个文件的目录"""
        for i in range(3):
            content = {
                "name": f"套件{i}",
                "test_cases": [
                    {
                        "name": f"用例{i}",
                        "steps": [{"name": "步骤", "method": "GET", "url": "https://example.com"}]
                    }
                ]
            }
            self._create_yaml_file(f"suite_{i}.yaml", content)

        suites = self.loader.load_all_in_dir(self.temp_dir)
        assert len(suites) == 3
        names = [s.name for s in suites]
        assert "套件0" in names
        assert "套件1" in names
        assert "套件2" in names

    def test_load_all_with_one_invalid_file(self):
        """目录中有一个文件格式错误时，全部加载失败"""
        # 创建一个合法文件
        self._create_yaml_file("good.yaml", {
            "name": "合法套件",
            "test_cases": [
                {"name": "用例", "steps": [{"name": "步骤", "method": "GET", "url": "https://example.com"}]}
            ]
        })
        # 创建一个非法文件
        self._create_yaml_file("bad.yaml", {"name": "非法套件"})

        with pytest.raises(CaseLoadError):
            self.loader.load_all_in_dir(self.temp_dir)