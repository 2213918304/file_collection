from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models import Setting
from app.utils.decorators import admin_required

settings_bp = Blueprint('settings', __name__)

# 允许的配置键
ALLOWED_SETTINGS = [
    'smtp_host',
    'smtp_port',
    'smtp_user',
    'smtp_password',
    'max_file_size',
    'default_naming_rule'
]

@settings_bp.route('', methods=['GET'])
@jwt_required()
@admin_required
def get_settings():
    """获取系统配置"""
    settings = Setting.query.all()
    result = {}
    for s in settings:
        # 不返回敏感信息的完整值
        if s.key == 'smtp_password' and s.value:
            result[s.key] = '******'
        else:
            result[s.key] = s.value
    return jsonify(result)

@settings_bp.route('', methods=['PUT'])
@jwt_required()
@admin_required
def update_settings():
    """更新系统配置"""
    data = request.get_json()
    
    for key, value in data.items():
        if key not in ALLOWED_SETTINGS:
            continue
        
        # 如果密码是掩码，跳过更新
        if key == 'smtp_password' and value == '******':
            continue
        
        Setting.set(key, value)
    
    return jsonify({'message': '保存成功'})

@settings_bp.route('/<key>', methods=['GET'])
@jwt_required()
@admin_required
def get_setting(key):
    """获取单个配置"""
    if key not in ALLOWED_SETTINGS:
        return jsonify({'error': {'code': 'INVALID_KEY', 'message': '无效的配置键'}}), 400
    
    value = Setting.get(key)
    
    # 不返回敏感信息
    if key == 'smtp_password' and value:
        value = '******'
    
    return jsonify({'key': key, 'value': value})
