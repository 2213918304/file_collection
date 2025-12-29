"""
命名模板模型 - 支持文件和文件夹的命名规则
"""
from app import db
from datetime import datetime
import json


class NamingTemplate(db.Model):
    """命名模板 - 可复用的命名规则"""
    __tablename__ = 'naming_templates'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)  # 模板名称，如"标准学号姓名"
    description = db.Column(db.String(500))  # 模板描述
    template_type = db.Column(db.String(20), default='file')  # 'file' | 'folder'
    rule = db.Column(db.String(500), nullable=False)  # 命名规则，如 {class}_{student_id}_{name}
    is_system = db.Column(db.Boolean, default=False)  # 是否系统预设
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'template_type': self.template_type,
            'rule': self.rule,
            'is_system': self.is_system,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class PackageStructure(db.Model):
    """打包结构模板 - 定义文件夹树状结构"""
    __tablename__ = 'package_structures'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)  # 结构名称
    description = db.Column(db.String(500))
    # 树状结构定义，JSON格式
    # 示例: [
    #   {"type": "folder", "template_id": 1, "children": [
    #     {"type": "folder", "template_id": 2, "children": [
    #       {"type": "file", "template_id": 3}
    #     ]}
    #   ]}
    # ]
    structure = db.Column(db.JSON, nullable=False)
    is_system = db.Column(db.Boolean, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'structure': self.structure,
            'is_system': self.is_system,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


def init_system_templates():
    """初始化系统预设模板"""
    # 文件命名模板
    file_templates = [
        {
            'name': '学号_姓名',
            'description': '简洁格式：学号_姓名',
            'template_type': 'file',
            'rule': '{student_id}_{name}',
            'is_system': True
        },
        {
            'name': '班级_学号_姓名',
            'description': '标准格式：班级_学号_姓名',
            'template_type': 'file',
            'rule': '{class}_{student_id}_{name}',
            'is_system': True
        },
        {
            'name': '姓名_学号_任务',
            'description': '包含任务名：姓名_学号_任务名',
            'template_type': 'file',
            'rule': '{name}_{student_id}_{task}',
            'is_system': True
        },
        {
            'name': '保留原文件名',
            'description': '不重命名，保留学生上传的原始文件名',
            'template_type': 'file',
            'rule': '{original}',
            'is_system': True
        }
    ]
    
    # 文件夹命名模板
    folder_templates = [
        {
            'name': '班级',
            'description': '仅班级名称',
            'template_type': 'folder',
            'rule': '{class}',
            'is_system': True
        },
        {
            'name': '学号_姓名',
            'description': '学号_姓名',
            'template_type': 'folder',
            'rule': '{student_id}_{name}',
            'is_system': True
        },
        {
            'name': '班级_学号_姓名',
            'description': '完整学生信息',
            'template_type': 'folder',
            'rule': '{class}_{student_id}_{name}',
            'is_system': True
        },
        {
            'name': '槽位名称',
            'description': '按文件槽位分类',
            'template_type': 'folder',
            'rule': '{slot}',
            'is_system': True
        }
    ]
    
    # 打包结构预设
    structures = [
        {
            'name': '扁平结构',
            'description': '所有文件直接放在根目录',
            'structure': [{'type': 'file', 'template_id': None, 'use_task_rule': True}],
            'is_system': True
        },
        {
            'name': '按学生分文件夹',
            'description': '班级_学号_姓名/文件',
            'structure': [
                {
                    'type': 'folder',
                    'rule': '{class}_{student_id}_{name}',
                    'children': [{'type': 'file', 'template_id': None, 'use_task_rule': True}]
                }
            ],
            'is_system': True
        },
        {
            'name': '按班级再按学生',
            'description': '班级/学号_姓名/文件',
            'structure': [
                {
                    'type': 'folder',
                    'rule': '{class}',
                    'children': [
                        {
                            'type': 'folder',
                            'rule': '{student_id}_{name}',
                            'children': [{'type': 'file', 'template_id': None, 'use_task_rule': True}]
                        }
                    ]
                }
            ],
            'is_system': True
        },
        {
            'name': '按槽位分类',
            'description': '槽位名/班级_学号_姓名.ext',
            'structure': [
                {
                    'type': 'folder',
                    'rule': '{slot}',
                    'children': [
                        {'type': 'file', 'rule': '{class}_{student_id}_{name}'}
                    ]
                }
            ],
            'is_system': True
        }
    ]
    
    return file_templates, folder_templates, structures
