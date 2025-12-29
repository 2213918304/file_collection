from functools import wraps
from flask import jsonify, g
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.models import User

def admin_required(f):
    """装饰器：要求管理员权限"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            verify_jwt_in_request()
            user_id = get_jwt_identity()
            user = User.query.get(int(user_id))
            
            if not user or user.role != 'admin':
                return jsonify({'error': {'code': 'FORBIDDEN', 'message': '需要管理员权限'}}), 403
            
            return f(*args, **kwargs)
        except Exception as e:
            print(f"JWT Error: {type(e).__name__}: {e}")
            return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': '请先登录'}}), 401
    return decorated_function

def manager_required(f):
    """装饰器：要求管理权限（管理员或有管理权限的学生）"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            verify_jwt_in_request()
            user_id = get_jwt_identity()
            user = User.query.get(int(user_id))
            
            if not user:
                return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': '请先登录'}}), 401
            
            # 管理员或有管理权限的学生
            if user.role != 'admin' and not user.can_manage:
                return jsonify({'error': {'code': 'FORBIDDEN', 'message': '需要管理权限'}}), 403
            
            return f(*args, **kwargs)
        except Exception as e:
            print(f"JWT Error: {type(e).__name__}: {e}")
            return jsonify({'error': {'code': 'UNAUTHORIZED', 'message': '请先登录'}}), 401
    return decorated_function

def get_current_user():
    """获取当前登录用户"""
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        if user_id:
            return User.query.get(int(user_id))
    except:
        pass
    return None
