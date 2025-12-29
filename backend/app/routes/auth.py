from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import db
from app.models import User, Class, CustomField

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """学生注册"""
    data = request.get_json()
    
    # 验证必填字段
    required_fields = ['username', 'password', 'email', 'student_id', 'name', 'class_id']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': {'code': 'MISSING_FIELD', 'message': f'缺少必填字段: {field}'}}), 400
    
    # 检查用户名是否已存在
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': {'code': 'USERNAME_EXISTS', 'message': '用户名已存在'}}), 400
    
    # 检查班级是否存在
    class_obj = Class.query.get(data['class_id'])
    if not class_obj:
        return jsonify({'error': {'code': 'CLASS_NOT_FOUND', 'message': '班级不存在'}}), 400
    
    # 验证必填的自定义字段
    custom_fields_def = CustomField.query.filter_by(required=True).all()
    custom_fields_data = data.get('custom_fields', {})
    for field_def in custom_fields_def:
        if not custom_fields_data.get(field_def.name):
            return jsonify({'error': {'code': 'MISSING_FIELD', 'message': f'缺少必填字段: {field_def.label}'}}), 400
    
    # 创建用户
    user = User(
        username=data['username'],
        email=data['email'],
        role='student',
        student_id=data['student_id'],
        name=data['name'],
        class_id=data['class_id'],
        custom_fields=custom_fields_data
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    # 生成 token
    token = create_access_token(identity=str(user.id))
    
    return jsonify({
        'token': token,
        'user': user.to_dict(include_class=True)
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': {'code': 'MISSING_CREDENTIALS', 'message': '请输入用户名和密码'}}), 400
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': {'code': 'AUTH_INVALID_CREDENTIALS', 'message': '用户名或密码错误'}}), 401
    
    token = create_access_token(identity=str(user.id))
    
    return jsonify({
        'token': token,
        'user': user.to_dict(include_class=True)
    })

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_me():
    """获取当前用户信息"""
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    
    if not user:
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '用户不存在'}}), 404
    
    return jsonify(user.to_dict(include_class=True))

@auth_bp.route('/search-students', methods=['GET'])
def search_students():
    """搜索学生（用于快捷登录）"""
    keyword = request.args.get('keyword', '')
    if len(keyword) < 2:
        return jsonify([])
    
    students = User.query.filter(
        User.role == 'student',
        db.or_(
            User.student_id.like(f'%{keyword}%'),
            User.name.like(f'%{keyword}%')
        )
    ).limit(10).all()
    
    return jsonify([{
        'id': s.id,
        'student_id': s.student_id,
        'name': s.name,
        'class_name': s.class_.name if s.class_ else ''
    } for s in students])

@auth_bp.route('/quick-login', methods=['POST'])
def quick_login():
    """快捷登录（无需密码，仅用于浏览）"""
    data = request.get_json()
    student_id = data.get('student_id')
    
    if not student_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '缺少学生ID'}}), 400
    
    user = User.query.get(student_id)
    if not user or user.role != 'student':
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '学生不存在'}}), 404
    
    # 检查是否允许快捷登录
    if hasattr(user, 'allow_quick_login') and user.allow_quick_login == False:
        return jsonify({'error': {'code': 'QUICK_LOGIN_DISABLED', 'message': '该用户已禁用快捷登录，请使用密码登录'}}), 403
    
    token = create_access_token(identity=str(user.id))
    
    return jsonify({
        'token': token,
        'user': user.to_dict(include_class=True)
    })

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """修改密码"""
    data = request.get_json()
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    if not new_password or len(new_password) < 6:
        return jsonify({'error': {'code': 'INVALID_PASSWORD', 'message': '密码长度至少6位'}}), 400
    
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    
    if not user:
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '用户不存在'}}), 404
    
    # 如果用户已设置密码且不允许快捷登录，需要验证旧密码
    if user.password_changed and not user.allow_quick_login:
        if not old_password or not user.check_password(old_password):
            return jsonify({'error': {'code': 'WRONG_PASSWORD', 'message': '原密码错误'}}), 400
    
    user.set_password(new_password)
    user.password_changed = True
    db.session.commit()
    
    return jsonify({'message': '密码修改成功'})

@auth_bp.route('/update-profile', methods=['POST'])
@jwt_required()
def update_profile():
    """更新个人信息"""
    data = request.get_json()
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    
    if not user:
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '用户不存在'}}), 404
    
    # 更新基本信息
    if 'email' in data:
        user.email = data['email']
    if 'name' in data:
        user.name = data['name']
    if 'class_id' in data:
        user.class_id = data['class_id']
    if 'custom_fields' in data:
        user.custom_fields = data['custom_fields']
    
    # 检查是否完善了必要信息
    if user.email and user.class_id:
        user.profile_completed = True
    
    db.session.commit()
    return jsonify(user.to_dict(include_class=True))

@auth_bp.route('/update-settings', methods=['POST'])
@jwt_required()
def update_settings():
    """更新用户设置"""
    data = request.get_json()
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    
    if not user:
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '用户不存在'}}), 404
    
    # 更新快捷登录设置
    if 'allow_quick_login' in data:
        # 如果要禁用快捷登录，必须先设置密码
        if not data['allow_quick_login'] and not user.password_changed:
            return jsonify({'error': {'code': 'PASSWORD_REQUIRED', 'message': '禁用快捷登录前请先设置密码'}}), 400
        user.allow_quick_login = data['allow_quick_login']
    
    db.session.commit()
    return jsonify(user.to_dict(include_class=True))

@auth_bp.route('/verify-password', methods=['POST'])
@jwt_required()
def verify_password():
    """验证密码（用于敏感操作）"""
    data = request.get_json()
    password = data.get('password')
    
    if not password:
        return jsonify({'error': {'code': 'MISSING_PASSWORD', 'message': '请输入密码'}}), 400
    
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    
    if not user:
        return jsonify({'error': {'code': 'USER_NOT_FOUND', 'message': '用户不存在'}}), 404
    
    if not user.check_password(password):
        return jsonify({'error': {'code': 'WRONG_PASSWORD', 'message': '密码错误'}}), 400
    
    return jsonify({'verified': True})
