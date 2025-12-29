"""
打包服务 - 支持多种打包格式和自定义结构
"""
import os
import io
import re
import zipfile
from app.models import Task, User, Submission, PackageStructure
from app.services.naming_service import apply_naming_rule


def get_file_path(submission):
    """获取文件的绝对路径"""
    file_path = submission.file_path
    if not os.path.isabs(file_path):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        file_path = os.path.join(base_dir, file_path)
    return file_path


def sanitize_path(name: str) -> str:
    """清理路径中的非法字符"""
    if not name:
        return ''
    return "".join(c for c in name if c not in r'\/:*?"<>|')


def apply_structure_rule(rule: str, context: dict) -> str:
    """应用结构规则生成路径名"""
    if not rule:
        return ''
    
    result = rule
    for key, value in context.items():
        result = result.replace(f'{{{key}}}', sanitize_path(str(value) if value else ''))
    
    # 清理未替换的变量
    result = re.sub(r'\{[^}]+\}', '', result)
    # 清理连续分隔符
    result = re.sub(r'[_\-]{2,}', '_', result)
    result = result.strip('_- ')
    
    return result or '未命名'


def build_file_path(structure: list, submission, user, task) -> str:
    """根据结构定义构建文件路径"""
    context = {
        'class': user.class_.name if user.class_ else '未分班',
        'student_id': user.student_id or '',
        'name': user.name or '',
        'task': task.title,
        'slot': submission.slot_name or '默认',
        'original': os.path.splitext(submission.original_filename)[0]
    }
    
    # 添加自定义字段
    if user.custom_fields:
        context.update(user.custom_fields)
    
    path_parts = []
    current_nodes = structure
    
    while current_nodes:
        node = current_nodes[0]
        if node['type'] == 'folder':
            folder_name = apply_structure_rule(node.get('rule'), context)
            if folder_name:
                path_parts.append(folder_name)
            current_nodes = node.get('children', [])
        else:
            # 文件节点
            if node.get('rule'):
                file_name = apply_structure_rule(node['rule'], context)
                _, ext = os.path.splitext(submission.original_filename)
                file_name = file_name + ext.lower()
            else:
                # 使用任务默认命名规则或原文件名
                file_name = submission.renamed_filename
            path_parts.append(file_name)
            break
    
    return '/'.join(path_parts)


def package_with_structure(task, submissions, structure: list):
    """使用自定义结构打包"""
    memory_file = io.BytesIO()
    
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for submission in submissions:
            user = User.query.get(submission.user_id)
            if not user:
                continue
            
            file_path = get_file_path(submission)
            if not os.path.exists(file_path):
                continue
            
            arcname = build_file_path(structure, submission, user, task)
            zf.write(file_path, arcname)
    
    memory_file.seek(0)
    return memory_file


def package_flat(task, submissions):
    """扁平模式：所有文件放在根目录"""
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zf:
        for submission in submissions:
            file_path = get_file_path(submission)
            if os.path.exists(file_path):
                zf.write(file_path, submission.renamed_filename)
    memory_file.seek(0)
    return memory_file


def package_by_student(task, submissions):
    """按学生分目录"""
    structure = [
        {
            'type': 'folder',
            'rule': '{class}_{student_id}_{name}',
            'children': [{'type': 'file', 'rule': None}]
        }
    ]
    return package_with_structure(task, submissions, structure)


def package_by_class(task, submissions):
    """按班级再按学生分目录"""
    structure = [
        {
            'type': 'folder',
            'rule': '{class}',
            'children': [
                {
                    'type': 'folder',
                    'rule': '{student_id}_{name}',
                    'children': [{'type': 'file', 'rule': None}]
                }
            ]
        }
    ]
    return package_with_structure(task, submissions, structure)


def package_by_slot(task, submissions):
    """按槽位分目录"""
    structure = [
        {
            'type': 'folder',
            'rule': '{slot}',
            'children': [
                {'type': 'file', 'rule': '{class}_{student_id}_{name}'}
            ]
        }
    ]
    return package_with_structure(task, submissions, structure)


def package_nested_zip(task, submissions):
    """每人独立压缩包"""
    memory_file = io.BytesIO()
    
    user_submissions = {}
    for submission in submissions:
        if submission.user_id not in user_submissions:
            user_submissions[submission.user_id] = []
        user_submissions[submission.user_id].append(submission)
    
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as main_zf:
        for user_id, user_subs in user_submissions.items():
            user = User.query.get(user_id)
            if not user:
                continue
            
            class_name = user.class_.name if user.class_ else '未分班'
            zip_name = sanitize_path(f"{class_name}_{user.student_id}_{user.name}.zip")
            
            student_zip = io.BytesIO()
            with zipfile.ZipFile(student_zip, 'w', zipfile.ZIP_DEFLATED) as szf:
                for submission in user_subs:
                    file_path = get_file_path(submission)
                    if os.path.exists(file_path):
                        if submission.slot_name:
                            _, ext = os.path.splitext(submission.original_filename)
                            file_name = f"{submission.slot_name}{ext}"
                        else:
                            file_name = submission.renamed_filename
                        szf.write(file_path, file_name)
            
            student_zip.seek(0)
            main_zf.writestr(zip_name, student_zip.read())
    
    memory_file.seek(0)
    return memory_file


# 打包模式映射
PACKAGE_MODES = {
    'flat': {
        'name': '扁平模式',
        'description': '所有文件放在根目录',
        'handler': package_flat
    },
    'by_student': {
        'name': '按学生分目录',
        'description': '班级_学号_姓名/文件',
        'handler': package_by_student
    },
    'by_class': {
        'name': '按班级分目录',
        'description': '班级/学号_姓名/文件',
        'handler': package_by_class
    },
    'by_slot': {
        'name': '按文件类型分目录',
        'description': '槽位名/班级_学号_姓名.ext',
        'handler': package_by_slot
    },
    'nested_zip': {
        'name': '每人独立压缩包',
        'description': '每个学生生成独立的zip',
        'handler': package_nested_zip
    }
}


def get_package_modes():
    """获取所有打包模式"""
    return [
        {'key': k, 'name': v['name'], 'description': v['description']}
        for k, v in PACKAGE_MODES.items()
    ]


def create_package(task_id: int, mode: str = 'by_student', structure_id: int = None):
    """
    创建打包文件
    :param task_id: 任务ID
    :param mode: 打包模式
    :param structure_id: 自定义结构ID（可选）
    :return: (BytesIO, filename)
    """
    task = Task.query.get(task_id)
    if not task:
        raise ValueError('任务不存在')
    
    submissions = Submission.query.filter_by(task_id=task_id).all()
    if not submissions:
        raise ValueError('暂无提交')
    
    # 如果指定了自定义结构
    if structure_id:
        structure = PackageStructure.query.get(structure_id)
        if structure:
            memory_file = package_with_structure(task, submissions, structure.structure)
            filename = sanitize_path(f"{task.title}_{structure.name}.zip")
            return memory_file, filename
    
    # 使用预设模式
    if mode not in PACKAGE_MODES:
        mode = 'by_student'
    
    handler = PACKAGE_MODES[mode]['handler']
    memory_file = handler(task, submissions)
    
    filename = sanitize_path(f"{task.title}_{PACKAGE_MODES[mode]['name']}.zip")
    return memory_file, filename
