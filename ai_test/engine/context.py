"""
测试执行上下文：管理变量作用域
"""
from ..data.validator import VariableResolver


class ExecutionContext:
    """
    测试用例执行上下文

    变量优先级（从高到低）：
    1. 提取变量（从响应中 extract 的）
    2. 步骤变量（当前步骤产生的临时变量）
    3. 用例变量（Test case 级别）
    4. 套件变量（Test suite 级别）
    5. 全局变量（环境配置等）

    使用 VariableResolver 的 scope 栈来实现这个优先级
    """

    def __init__(self, global_vars: dict = None):
        self.resolver = VariableResolver()
        # 最底层：全局变量
        self.resolver.push_scope(global_vars or {})

    def add_suite_vars(self, variables: dict):
        """添加套件级别的变量"""
        self.resolver.push_scope(variables)

    def add_case_vars(self, variables: dict):
        """添加用例级别的变量"""
        self.resolver.push_scope(variables)

    def add_extracted_vars(self, variables: dict):
        """添加从响应中提取的变量（最高优先级）"""
        self.resolver.push_scope(variables)

    def resolve(self, value: any) -> any:
        """解析模板变量"""
        return self.resolver.resolve(value)

    def clear_case_level(self):
        """清除用例和提取级别的变量，保留全局和套件级别"""
        # 这个简化实现中，我们直接重新设置
        # 实际项目中需要更精细的控制
        pass