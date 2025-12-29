"""
文件命名规则处理服务

支持的内置变量:
- {class}: 班级名称
- {student_id}: 学号
- {name}: 学生姓名
- {task}: 任务标题
- {date}: 提交日期 (YYYYMMDD)
- {ext}: 文件扩展名

支持的自定义变量:
- 任何在 custom_fields 表中定义的字段，如 {major}, {school}, {grade} 等
"""
import re
import os
from datetime import datetime
from typing import Dict, Optional


def sanitize_filename(name: str) -> str:
    """
    清理文件名中的非法字符
    
    Args:
        name: 原始文件名或字段值
    
    Returns:
        清理后的安全文件名
    """
    if not name:
        return ''
    
    # 替换 Windows 和 Unix 文件系统中的非法字符
    illegal_chars = r'[<>:"/\\|?*\x00-\x1f]'
    result = re.sub(illegal_chars, '_', str(name))
    
    # 移除首尾空格和点
    result = result.strip(' .')
    
    # 限制长度
    if len(result) > 100:
        result = result[:100]
    
    return result


def apply_naming_rule(
    rule: str,
    user_context: Dict[str, str],
    task_title: str,
    original_filename: str,
    submit_date: Optional[datetime] = None
) -> str:
    """
    应用命名规则生成文件名
    
    Args:
        rule: 命名规则模板，如 "{class}_{student_id}_{name}_{task}"
        user_context: 用户上下文，包含 student_id, name, class 和所有自定义字段
        task_title: 任务标题
        original_filename: 原始文件名（用于获取扩展名）
        submit_date: 提交日期，默认为当前时间
    
    Returns:
        生成的文件名（包含扩展名）
    
    Example:
        >>> context = {
        ...     'student_id': '20230001',
        ...     'name': '张三',
        ...     'class': '计算机2301',
        ...     'major': '计算机科学',
        ...     'school': '信息学院'
        ... }
        >>> apply_naming_rule(
        ...     '{class}_{student_id}_{name}',
        ...     context,
        ...     '实验报告1',
        ...     'report.pdf'
        ... )
        '计算机2301_20230001_张三.pdf'
    """
    if not rule:
        rule = '{class}_{student_id}_{name}'
    
    if submit_date is None:
        submit_date = datetime.utcnow()
    
    # 获取文件扩展名
    _, ext = os.path.splitext(original_filename)
    ext = ext.lower()
    
    # 构建完整的变量上下文
    context = {
        'task': sanitize_filename(task_title),
        'date': submit_date.strftime('%Y%m%d'),
        'ext': ext,
    }
    
    # 添加用户上下文（包括内置字段和自定义字段）
    for key, value in user_context.items():
        context[key] = sanitize_filename(str(value) if value else '')
    
    # 替换变量
    result = rule
    for key, value in context.items():
        result = result.replace(f'{{{key}}}', value)
    
    # 检查是否还有未替换的变量
    remaining_vars = re.findall(r'\{(\w+)\}', result)
    for var in remaining_vars:
        # 未知变量替换为空字符串
        result = result.replace(f'{{{var}}}', '')
    
    # 清理连续的分隔符
    result = re.sub(r'[_\-]{2,}', '_', result)
    result = result.strip('_- ')
    
    # 确保文件名不为空
    if not result:
        result = f'submission_{submit_date.strftime("%Y%m%d%H%M%S")}'
    
    # 添加扩展名
    if ext and not result.endswith(ext):
        result = result + ext
    
    return result


def validate_naming_rule(rule: str) -> tuple[bool, str]:
    """
    验证命名规则是否有效
    
    Args:
        rule: 命名规则模板
    
    Returns:
        (is_valid, error_message) 元组
    """
    if not rule:
        return False, '命名规则不能为空'
    
    # 检查是否包含至少一个变量
    variables = re.findall(r'\{(\w+)\}', rule)
    if not variables:
        return False, '命名规则至少需要包含一个变量，如 {student_id}'
    
    # 检查是否包含非法字符
    # 移除变量后检查剩余字符
    remaining = re.sub(r'\{\w+\}', '', rule)
    illegal_chars = r'[<>:"/\\|?*]'
    if re.search(illegal_chars, remaining):
        return False, '命名规则包含非法字符'
    
    return True, ''


def get_builtin_variables() -> list[dict]:
    """
    获取内置变量列表
    
    Returns:
        内置变量信息列表
    """
    return [
        {'name': 'student_id', 'label': '学号', 'description': '学生的学号'},
        {'name': 'name', 'label': '姓名', 'description': '学生的姓名'},
        {'name': 'class', 'label': '班级', 'description': '学生所属班级名称'},
        {'name': 'task', 'label': '任务名称', 'description': '作业任务的标题'},
        {'name': 'date', 'label': '提交日期', 'description': '文件提交日期，格式 YYYYMMDD'},
        {'name': 'ext', 'label': '文件扩展名', 'description': '原始文件的扩展名，如 .pdf'},
    ]
