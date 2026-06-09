"""
变量解析器测试
测试模板变量解析、作用域、多层嵌套等
"""
import pytest
from ai_test.data.validator import VariableResolver, VariableName


class TestVariableName:
    """变量名校验"""

    def test_valid_names(self):
        assert VariableName("token") == "token"
        assert VariableName("user_id") == "user_id"
        assert VariableName("baseURL123") == "baseURL123"

    def test_invalid_name_with_dash(self):
        with pytest.raises(ValueError):
            VariableName("user-id")

    def test_invalid_name_with_dot(self):
        with pytest.raises(ValueError):
            VariableName("user.id")

    def test_invalid_name_empty(self):
        with pytest.raises(ValueError):
            VariableName("")


class TestVariableResolver:
    """模板变量解析器"""

    def setup_method(self):
        self.resolver = VariableResolver()

    def test_resolve_simple_variable(self):
        """解析简单变量"""
        self.resolver.push_scope({"name": "张三"})
        result = self.resolver.resolve("{{name}}")
        assert result == "张三"

    def test_resolve_multiple_variables(self):
        """解析多个变量"""
        self.resolver.push_scope({
            "first_name": "张",
            "last_name": "三"
        })
        result = self.resolver.resolve("{{first_name}}{{last_name}}")
        assert result == "张三"

    def test_resolve_mixed_text(self):
        """变量和普通文本混合"""
        self.resolver.push_scope({"user_id": "123"})
        result = self.resolver.resolve("/users/{{user_id}}/profile")
        assert result == "/users/123/profile"

    def test_resolve_undefined_variable(self):
        """未定义变量保留原样"""
        result = self.resolver.resolve("{{undefined_var}}")
        assert result == "{{undefined_var}}"

    def test_resolve_with_scope_priority(self):
        """作用域优先级：后压入的作用域优先"""
        self.resolver.push_scope({"key": "outer"})
        self.resolver.push_scope({"key": "inner"})
        result = self.resolver.resolve("{{key}}")
        assert result == "inner"

    def test_resolve_with_pop_scope(self):
        """弹出作用域后回退到外层"""
        self.resolver.push_scope({"key": "outer"})
        self.resolver.push_scope({"key": "inner"})
        self.resolver.pop_scope()
        result = self.resolver.resolve("{{key}}")
        assert result == "outer"

    def test_resolve_dict_values(self):
        """解析字典中的变量"""
        self.resolver.push_scope({"name": "张三", "age": "30"})
        data = {"user": "{{name}}", "age": "{{age}}"}
        result = self.resolver.resolve(data)
        assert result == {"user": "张三", "age": "30"}

    def test_resolve_list_values(self):
        """解析列表中的变量"""
        self.resolver.push_scope({"env": "staging"})
        data = ["{{env}}", "{{env}}-backup"]
        result = self.resolver.resolve(data)
        assert result == ["staging", "staging-backup"]

    def test_resolve_nested_structure(self):
        """解析嵌套结构"""
        self.resolver.push_scope({"base_url": "https://api.example.com", "version": "v1"})
        data = {
            "url": "{{base_url}}/{{version}}/users",
            "headers": {
                "X-Version": "{{version}}"
            },
            "tags": ["{{version}}", "api"]
        }
        result = self.resolver.resolve(data)
        assert result["url"] == "https://api.example.com/v1/users"
        assert result["headers"]["X-Version"] == "v1"
        assert result["tags"][0] == "v1"

    def test_resolve_no_template(self):
        """没有模板变量的字符串直接返回"""
        result = self.resolver.resolve("plain text")
        assert result == "plain text"

    def test_resolve_non_string_value(self):
        """非字符串值原样返回"""
        assert self.resolver.resolve(123) == 123
        assert self.resolver.resolve(True) is True
        assert self.resolver.resolve(None) is None

    def test_resolve_url_with_port(self):
        """URL 中包含端口号"""
        self.resolver.push_scope({"host": "localhost", "port": "8080"})
        result = self.resolver.resolve("http://{{host}}:{{port}}/api")
        assert result == "http://localhost:8080/api"

    def test_resolve_multiple_scopes(self):
        """多层作用域栈"""
        self.resolver.push_scope({"env": "prod"})
        self.resolver.push_scope({"service": "user-api"})
        self.resolver.push_scope({"endpoint": "/users"})
        result = self.resolver.resolve("{{env}}/{{service}}{{endpoint}}")
        assert result == "prod/user-api/users"

    def test_pop_empty_scope_does_not_error(self):
        """弹出空栈不应该报错"""
        self.resolver.pop_scope()  # 栈是空的
        self.resolver.pop_scope()
        # 不应该抛出异常

    def test_resolve_partial_template(self):
        """部分匹配模板的情况"""
        # self.resolver.push_scope({"key": "value"})
        # # 只有一个花括号的情况
        # assert self.resolver.resolve("{key}") == "{key}"
        # # 三个花括号的情况
        # assert self.resolver.resolve("{{{key}}}") == "{{{key}}}"

        self.resolver.push_scope({"key": "value"})
        # 只有一个花括号的情况 —— 不会被解析，原样返回
        assert self.resolver.resolve("{key}") == "{key}"
        # 三个花括号的情况 —— 也不会被解析，原样返回
        assert self.resolver.resolve("{{{key}}}") == "{{{key}}}"
        # 标准双花括号 —— 正常解析
        assert self.resolver.resolve("{{key}}") == "value"