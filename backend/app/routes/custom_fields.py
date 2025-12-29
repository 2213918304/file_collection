from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models import CustomField
from app.utils.decorators import admin_required

custom_fields_bp = Blueprint('custom_fields', __name__)

@custom_fields_bp.route('', methods=['GET'])
def get_custom_fields():
    """获取所有自定义字段定义"""
    fields = CustomField.query.order_by(CustomField.sort_order).all()
    return jsonify([f.to_dict() for f in fields])

@custom_fields_bp.route('', methods=['POST'])
@jwt_required()
@admin_required
def create_custom_field():
    """创建自定义字段"""
    data = request.get_json()
    
    if not data.get('name') or not data.get('label'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '字段名和显示名称不能为空'}}), 400
    
    # 字段名只能是英文字母、数字和下划线
    name = data['name'].lower().strip()
    if not name.replace('_', '').isalnum():
        return jsonify({'error': {'code': 'INVALID_NAME', 'message': '字段名只能包含英文字母、数字和下划线'}}), 400
    
    # 检查是否与内置字段冲突
    builtin_fields = ['student_id', 'name', 'email', 'class', 'task', 'date', 'ext']
    if name in builtin_fields:
        return jsonify({'error': {'code': 'RESERVED_NAME', 'message': f'字段名 {name} 是系统保留字段'}}), 400
    
    # 检查是否已存在
    if CustomField.query.filter_by(name=name).first():
        return jsonify({'error': {'code': 'FIELD_EXISTS', 'message': '字段名已存在'}}), 400
    
    field = CustomField(
        name=name,
        label=data['label'],
        field_type=data.get('field_type', 'text'),
        options=data.get('options'),
        required=data.get('required', False),
        placeholder=data.get('placeholder'),
        sort_order=data.get('sort_order', 0)
    )
    db.session.add(field)
    db.session.commit()
    
    return jsonify(field.to_dict()), 201

@custom_fields_bp.route('/<int:field_id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_custom_field(field_id):
    """更新自定义字段"""
    field = CustomField.query.get(field_id)
    if not field:
        return jsonify({'error': {'code': 'FIELD_NOT_FOUND', 'message': '字段不存在'}}), 404
    
    data = request.get_json()
    
    if data.get('label'):
        field.label = data['label']
    if data.get('field_type'):
        field.field_type = data['field_type']
    if 'options' in data:
        field.options = data['options']
    if 'required' in data:
        field.required = data['required']
    if 'placeholder' in data:
        field.placeholder = data['placeholder']
    if 'sort_order' in data:
        field.sort_order = data['sort_order']
    
    db.session.commit()
    return jsonify(field.to_dict())

@custom_fields_bp.route('/<int:field_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_custom_field(field_id):
    """删除自定义字段"""
    field = CustomField.query.get(field_id)
    if not field:
        return jsonify({'error': {'code': 'FIELD_NOT_FOUND', 'message': '字段不存在'}}), 404
    
    db.session.delete(field)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})

@custom_fields_bp.route('/available-variables', methods=['GET'])
def get_available_variables():
    """获取所有可用于命名规则的变量"""
    # 内置变量
    builtin = [
        {'name': 'student_id', 'label': '学号', 'builtin': True},
        {'name': 'name', 'label': '姓名', 'builtin': True},
        {'name': 'class', 'label': '班级', 'builtin': True},
        {'name': 'task', 'label': '任务名称', 'builtin': True},
        {'name': 'date', 'label': '提交日期', 'builtin': True},
        {'name': 'ext', 'label': '文件扩展名', 'builtin': True},
    ]
    
    # 自定义变量
    custom_fields = CustomField.query.order_by(CustomField.sort_order).all()
    custom = [{'name': f.name, 'label': f.label, 'builtin': False} for f in custom_fields]
    
    return jsonify({
        'builtin': builtin,
        'custom': custom,
        'all': builtin + custom
    })
