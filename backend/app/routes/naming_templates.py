"""
命名模板管理 API
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models import NamingTemplate, PackageStructure, CustomField
from app.utils.decorators import get_current_user
from app.services.naming_service import get_builtin_variables

bp = Blueprint('naming_templates', __name__, url_prefix='/api/naming-templates')


@bp.route('', methods=['GET'])
@jwt_required()
def get_templates():
    """获取所有命名模板"""
    template_type = request.args.get('type')  # 'file' | 'folder' | None(all)
    
    query = NamingTemplate.query
    if template_type:
        query = query.filter_by(template_type=template_type)
    
    templates = query.order_by(NamingTemplate.is_system.desc(), NamingTemplate.id).all()
    return jsonify([t.to_dict() for t in templates])


@bp.route('', methods=['POST'])
@jwt_required()
def create_template():
    """创建命名模板"""
    user = get_current_user()
    data = request.json
    
    if not data.get('name') or not data.get('rule'):
        return jsonify({'error': {'message': '名称和规则不能为空'}}), 400
    
    template = NamingTemplate(
        name=data['name'],
        description=data.get('description', ''),
        template_type=data.get('template_type', 'file'),
        rule=data['rule'],
        is_system=False,
        created_by=user.id
    )
    
    db.session.add(template)
    db.session.commit()
    
    return jsonify(template.to_dict()), 201


@bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_template(id):
    """更新命名模板"""
    template = NamingTemplate.query.get_or_404(id)
    
    if template.is_system:
        return jsonify({'error': {'message': '系统模板不能修改'}}), 403
    
    data = request.json
    if data.get('name'):
        template.name = data['name']
    if data.get('description') is not None:
        template.description = data['description']
    if data.get('rule'):
        template.rule = data['rule']
    if data.get('template_type'):
        template.template_type = data['template_type']
    
    db.session.commit()
    return jsonify(template.to_dict())


@bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_template(id):
    """删除命名模板"""
    template = NamingTemplate.query.get_or_404(id)
    
    if template.is_system:
        return jsonify({'error': {'message': '系统模板不能删除'}}), 403
    
    db.session.delete(template)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})


@bp.route('/variables', methods=['GET'])
@jwt_required()
def get_variables():
    """获取所有可用变量（内置+自定义）"""
    # 内置变量
    builtin = get_builtin_variables()
    
    # 添加特殊变量
    builtin.append({
        'name': 'original',
        'label': '原文件名',
        'description': '保留学生上传的原始文件名'
    })
    builtin.append({
        'name': 'slot',
        'label': '槽位名',
        'description': '多文件模式下的槽位名称'
    })
    
    # 自定义字段
    custom_fields = CustomField.query.all()
    custom = [
        {'name': f.name, 'label': f.label, 'description': f'自定义字段: {f.label}'}
        for f in custom_fields
    ]
    
    return jsonify({
        'builtin': builtin,
        'custom': custom
    })


# ========== 打包结构 API ==========

@bp.route('/structures', methods=['GET'])
@jwt_required()
def get_structures():
    """获取所有打包结构"""
    structures = PackageStructure.query.order_by(
        PackageStructure.is_system.desc(), 
        PackageStructure.id
    ).all()
    return jsonify([s.to_dict() for s in structures])


@bp.route('/structures', methods=['POST'])
@jwt_required()
def create_structure():
    """创建打包结构"""
    user = get_current_user()
    data = request.json
    
    if not data.get('name') or not data.get('structure'):
        return jsonify({'error': {'message': '名称和结构不能为空'}}), 400
    
    structure = PackageStructure(
        name=data['name'],
        description=data.get('description', ''),
        structure=data['structure'],
        is_system=False,
        created_by=user.id
    )
    
    db.session.add(structure)
    db.session.commit()
    
    return jsonify(structure.to_dict()), 201


@bp.route('/structures/<int:id>', methods=['PUT'])
@jwt_required()
def update_structure(id):
    """更新打包结构"""
    structure = PackageStructure.query.get_or_404(id)
    
    if structure.is_system:
        return jsonify({'error': {'message': '系统结构不能修改'}}), 403
    
    data = request.json
    if data.get('name'):
        structure.name = data['name']
    if data.get('description') is not None:
        structure.description = data['description']
    if data.get('structure'):
        structure.structure = data['structure']
    
    db.session.commit()
    return jsonify(structure.to_dict())


@bp.route('/structures/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_structure(id):
    """删除打包结构"""
    structure = PackageStructure.query.get_or_404(id)
    
    if structure.is_system:
        return jsonify({'error': {'message': '系统结构不能删除'}}), 403
    
    db.session.delete(structure)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})


@bp.route('/preview', methods=['POST'])
@jwt_required()
def preview_naming():
    """预览命名效果"""
    data = request.json
    rule = data.get('rule', '{student_id}_{name}')
    
    # 示例数据
    sample = {
        'class': '计算机1班',
        'student_id': '2024001',
        'name': '张三',
        'task': '实验报告',
        'date': '20241229',
        'slot': '报告',
        'original': '我的文件'
    }
    
    # 添加自定义字段示例
    custom_fields = CustomField.query.all()
    for f in custom_fields:
        sample[f.name] = f'{f.label}示例'
    
    # 应用规则
    result = rule
    for key, value in sample.items():
        result = result.replace(f'{{{key}}}', value)
    
    return jsonify({
        'preview': result,
        'sample_data': sample
    })
