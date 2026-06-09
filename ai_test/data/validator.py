"""
变量名校验和模板变量解析
"""
import re
from typing import Any

# 变量名格式：字母、数字、下划线
VARIABLE_PATTERN = re.compile(r"^\w+$")

# 模板变量格式：{{variable_name}}
# TEMPLATE_PATTERN = re.compile(r"\{\{(\w+)\}\}")
TEMPLATE_PATTERN = re.compile(r"(?<!\{)\{\{(\w+)\}\}(?!\})")

def VariableName(v: str) -> str:
    """校验变量名是否合法"""
    if not VARIABLE_PATTERN.match(v):
        raise ValueError(f"变量名不合法: {v}，只允许字母、数字、下划线")
    return v


class VariableResolver:
    """
    模板变量解析器
    支持多层嵌套的变量替换
    """

    def __init__(self):
        self._scopes: list[dict] = []  # 变量作用域栈

    def push_scope(self, variables: dict):
        """压入一个新的变量作用域"""
        self._scopes.append(variables)

    def pop_scope(self):
        """弹出当前作用域"""
        if self._scopes:
            self._scopes.pop()

    def resolve(self, value: Any) -> Any:
        """
        递归解析模板变量
        支持：字符串、dict、list 中的变量
        """
        if isinstance(value, str):
            return self._resolve_string(value)
        elif isinstance(value, dict):
            return {k: self.resolve(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [self.resolve(item) for item in value]
        else:
            return value

    def _resolve_string(self, value: str) -> str:
        """解析字符串中的模板变量"""

        def replacer(match):
            var_name = match.group(1)
            # 从最内层作用域向外查找
            for scope in reversed(self._scopes):
                if var_name in scope:
                    return str(scope[var_name])
            # 找不到变量，保留原样并打印警告
            print(f"警告: 变量 {{var_name}} 未定义，保留原样")
            return match.group(0)

        return TEMPLATE_PATTERN.sub(replacer, value)