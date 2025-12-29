"""
Property-based tests for naming rule module.

**Feature: file-collection-assistant, Property 3: 命名规则变量替换正确性**
**Validates: Requirements 2.2, 3.1**

对于任意命名规则模板和上下文变量，应用命名规则后生成的文件名应包含所有变量的值，
且不包含未替换的变量占位符。
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from app.services.naming_service import (
    apply_naming_rule, 
    sanitize_filename, 
    validate_naming_rule
)
from datetime import datetime

# 生成学号的策略
student_id_strategy = st.text(alphabet='0123456789', min_size=6, max_size=12)

# 生成姓名的策略
name_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L',)),
    min_size=2, max_size=10
).filter(lambda x: x and x.strip())

# 生成班级名的策略
class_name_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N')),
    min_size=2, max_size=20
).filter(lambda x: x and x.strip())

# 生成任务标题的策略
task_title_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_- '),
    min_size=2, max_size=50
).filter(lambda x: x and x.strip())

# 生成自定义字段值的策略
custom_field_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N')),
    min_size=1, max_size=30
).filter(lambda x: x and x.strip())

# 生成文件扩展名的策略
extension_strategy = st.sampled_from(['.pdf', '.docx', '.doc', '.zip', '.txt', '.xlsx'])


class TestNamingProperties:
    """命名规则属性测试"""
    
    @settings(max_examples=100)
    @given(
        student_id=student_id_strategy,
        name=name_strategy,
        class_name=class_name_strategy,
        task_title=task_title_strategy,
        ext=extension_strategy
    )
    def test_naming_rule_variable_replacement(
        self, student_id, name, class_name, task_title, ext
    ):
        """
        Property 3: 命名规则变量替换正确性
        
        对于任意命名规则模板和上下文变量，应用命名规则后：
        1. 生成的文件名应包含所有变量的值
        2. 不应包含未替换的变量占位符 {xxx}
        """
        assume(student_id and name and class_name and task_title)
        
        context = {
            'student_id': student_id,
            'name': name,
            'class': class_name
        }
        
        rule = '{class}_{student_id}_{name}'
        original_filename = f'test{ext}'
        
        result = apply_naming_rule(rule, context, task_title, original_filename)
        
        # 验证不包含未替换的变量占位符
        assert '{' not in result, f"结果不应包含未替换的变量: {result}"
        assert '}' not in result, f"结果不应包含未替换的变量: {result}"
        
        # 验证包含变量值（经过清理后）
        sanitized_student_id = sanitize_filename(student_id)
        sanitized_name = sanitize_filename(name)
        sanitized_class = sanitize_filename(class_name)
        
        assert sanitized_student_id in result, f"结果应包含学号: {result}"
        assert sanitized_name in result, f"结果应包含姓名: {result}"
        assert sanitized_class in result, f"结果应包含班级: {result}"
        
        # 验证扩展名正确
        assert result.endswith(ext), f"结果应以正确扩展名结尾: {result}"
    
    @settings(max_examples=100)
    @given(
        student_id=student_id_strategy,
        name=name_strategy,
        class_name=class_name_strategy,
        major=custom_field_strategy,
        school=custom_field_strategy,
        task_title=task_title_strategy,
        ext=extension_strategy
    )
    def test_custom_fields_in_naming_rule(
        self, student_id, name, class_name, major, school, task_title, ext
    ):
        """
        测试自定义字段在命名规则中的使用
        """
        assume(student_id and name and class_name and major and school and task_title)
        
        context = {
            'student_id': student_id,
            'name': name,
            'class': class_name,
            'major': major,
            'school': school
        }
        
        rule = '{school}_{major}_{student_id}_{name}'
        original_filename = f'test{ext}'
        
        result = apply_naming_rule(rule, context, task_title, original_filename)
        
        # 验证不包含未替换的变量
        assert '{' not in result
        assert '}' not in result
        
        # 验证包含自定义字段值
        sanitized_major = sanitize_filename(major)
        sanitized_school = sanitize_filename(school)
        
        assert sanitized_major in result, f"结果应包含专业: {result}"
        assert sanitized_school in result, f"结果应包含学校: {result}"
    
    @settings(max_examples=100)
    @given(
        student_id=student_id_strategy,
        name=name_strategy,
        task_title=task_title_strategy
    )
    def test_date_variable_format(self, student_id, name, task_title):
        """
        测试日期变量格式正确
        """
        assume(student_id and name and task_title)
        
        context = {
            'student_id': student_id,
            'name': name,
            'class': 'TestClass'
        }
        
        rule = '{student_id}_{date}'
        test_date = datetime(2024, 12, 27, 10, 30, 0)
        
        result = apply_naming_rule(
            rule, context, task_title, 'test.pdf', submit_date=test_date
        )
        
        # 验证日期格式
        assert '20241227' in result, f"结果应包含正确格式的日期: {result}"
    
    @settings(max_examples=50)
    @given(
        text=st.text(min_size=1, max_size=100)
    )
    def test_sanitize_filename_removes_illegal_chars(self, text):
        """
        测试文件名清理移除非法字符
        """
        result = sanitize_filename(text)
        
        # 验证不包含非法字符
        illegal_chars = '<>:"/\\|?*'
        for char in illegal_chars:
            assert char not in result, f"结果不应包含非法字符 '{char}': {result}"
    
    @settings(max_examples=50)
    @given(
        student_id=student_id_strategy,
        name=name_strategy
    )
    def test_unknown_variables_handled_gracefully(self, student_id, name):
        """
        测试未知变量被优雅处理
        """
        assume(student_id and name)
        
        context = {
            'student_id': student_id,
            'name': name,
            'class': 'TestClass'
        }
        
        # 使用包含未知变量的规则
        rule = '{student_id}_{unknown_field}_{name}'
        
        result = apply_naming_rule(rule, context, 'Task', 'test.pdf')
        
        # 验证未知变量被移除，不会导致错误
        assert '{unknown_field}' not in result
        assert '{' not in result
        assert '}' not in result
        
        # 验证已知变量仍然存在
        assert sanitize_filename(student_id) in result
        assert sanitize_filename(name) in result
    
    def test_validate_naming_rule_valid(self):
        """测试有效命名规则验证"""
        valid_rules = [
            '{student_id}_{name}',
            '{class}_{student_id}_{name}_{task}',
            '{major}_{student_id}',
            '{date}_{student_id}_{name}'
        ]
        
        for rule in valid_rules:
            is_valid, error = validate_naming_rule(rule)
            assert is_valid, f"规则 '{rule}' 应该有效: {error}"
    
    def test_validate_naming_rule_invalid(self):
        """测试无效命名规则验证"""
        # 空规则
        is_valid, _ = validate_naming_rule('')
        assert not is_valid
        
        # 无变量
        is_valid, _ = validate_naming_rule('fixed_name')
        assert not is_valid
        
        # 包含非法字符
        is_valid, _ = validate_naming_rule('{student_id}/<name>')
        assert not is_valid
