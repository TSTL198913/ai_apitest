"""
YAML 加载器：从文件加载用例并进行 Pydantic 校验
"""
import yaml
from pathlib import Path
from .models import TestCase, TestSuiteModel


class CaseLoadError(Exception):
    """用例加载异常，包含具体文件和错误原因"""
    def __init__(self, file_path: str, errors: list):
        self.file_path = file_path
        self.errors = errors
        super().__init__(f"加载 {file_path} 失败: {errors}")


class YamlLoader:
    """
    YAML 用例加载器
    """

    def load_suite(self, file_path: str) -> TestSuiteModel:
        """加载一个完整的测试套件"""
        raw = self._read_yaml(file_path)
        try:
            suite = TestSuiteModel(**raw)
            return suite
        except Exception as e:
            raise CaseLoadError(file_path, [str(e)])

    def load_case(self, file_path: str) -> TestCase:
        """加载单个测试用例"""
        raw = self._read_yaml(file_path)
        try:
            case = TestCase(**raw)
            return case
        except Exception as e:
            raise CaseLoadError(file_path, [str(e)])

    def load_all_in_dir(self, dir_path: str) -> list[TestSuiteModel]:
        """加载目录下所有 YAML 文件"""
        suites = []
        errors = []

        yaml_files = list(Path(dir_path).glob("*.yaml")) + list(Path(dir_path).glob("*.yml"))
        yaml_files = sorted(set(yaml_files))

        for yaml_file in yaml_files:
            try:
                suites.append(self.load_suite(str(yaml_file)))
            except CaseLoadError as e:
                errors.append(e)

        if errors:
            error_msgs = [str(e) for e in errors]
            raise CaseLoadError(dir_path, error_msgs)

        return suites

    def _read_yaml(self, file_path: str) -> dict:
        """读取并解析 YAML 文件"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if data is None:
            raise ValueError(f"YAML 文件为空: {file_path}")

        return data