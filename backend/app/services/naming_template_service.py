"""
命名模板服务 - 初始化和应用命名模板
"""
from app import db
from app.models import NamingTemplate, PackageStructure


def init_default_naming_templates():
    """初始化默认命名模板"""
    # 检查是否已初始化
    if NamingTemplate.query.filter_by(is_system=True).first():
        return
    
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
    
    for t in file_templates + folder_templates:
        template = NamingTemplate(**t)
        db.session.add(template)
    
    # 打包结构预设
    structures = [
        {
            'name': '扁平结构',
            'description': '所有文件直接放在根目录',
            'structure': [{'type': 'file', 'rule': None}],
            'is_system': True
        },
        {
            'name': '按学生分文件夹',
            'description': '班级_学号_姓名/文件',
            'structure': [
                {
                    'type': 'folder',
                    'rule': '{class}_{student_id}_{name}',
                    'children': [{'type': 'file', 'rule': None}]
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
                            'children': [{'type': 'file', 'rule': None}]
                        }
                    ]
                }
            ],
            'is_system': True
        },
        {
            'name': '按槽位分类',
            'description': '槽位名/班级_学号_姓名.ext（多文件模式）',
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
    
    for s in structures:
        structure = PackageStructure(**s)
        db.session.add(structure)
    
    db.session.commit()
    print("默认命名模板初始化完成")
