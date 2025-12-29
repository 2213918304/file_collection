from flask import Blueprint, request, jsonify
from app import db
from app.models import Class
from app.utils.decorators import admin_required

classes_bp = Blueprint('classes', __name__)

@classes_bp.route('', methods=['GET'])
def get_classes():
    """获取班级列表"""
    classes = Class.query.all()
    return jsonify([c.to_dict() for c in classes])

@classes_bp.route('', methods=['POST'])
@admin_required
def create_class():
    """创建班级"""
    data = request.get_json()
    
    if not data.get('name'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '班级名称不能为空'}}), 400
    
    # 检查班级名是否已存在
    if Class.query.filter_by(name=data['name']).first():
        return jsonify({'error': {'code': 'CLASS_EXISTS', 'message': '班级名称已存在'}}), 400
    
    cls = Class(
        name=data['name'],
        description=data.get('description', '')
    )
    db.session.add(cls)
    db.session.commit()
    
    return jsonify(cls.to_dict()), 201

@classes_bp.route('/<int:class_id>', methods=['GET'])
def get_class(class_id):
    """获取班级详情"""
    cls = Class.query.get(class_id)
    if not cls:
        return jsonify({'error': {'code': 'CLASS_NOT_FOUND', 'message': '班级不存在'}}), 404
    return jsonify(cls.to_dict())

@classes_bp.route('/<int:class_id>', methods=['PUT'])
@admin_required
def update_class(class_id):
    """更新班级"""
    cls = Class.query.get(class_id)
    if not cls:
        return jsonify({'error': {'code': 'CLASS_NOT_FOUND', 'message': '班级不存在'}}), 404
    
    data = request.get_json()
    
    if data.get('name'):
        # 检查新名称是否与其他班级冲突
        existing = Class.query.filter_by(name=data['name']).first()
        if existing and existing.id != class_id:
            return jsonify({'error': {'code': 'CLASS_EXISTS', 'message': '班级名称已存在'}}), 400
        cls.name = data['name']
    
    if 'description' in data:
        cls.description = data['description']
    
    db.session.commit()
    return jsonify(cls.to_dict())

@classes_bp.route('/<int:class_id>', methods=['DELETE'])
@admin_required
def delete_class(class_id):
    """删除班级"""
    cls = Class.query.get(class_id)
    if not cls:
        return jsonify({'error': {'code': 'CLASS_NOT_FOUND', 'message': '班级不存在'}}), 404
    
    db.session.delete(cls)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})
