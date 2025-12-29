from app import db
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import json
import secrets

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='student')  # 'student' | 'admin'
    student_id = db.Column(db.String(50))
    name = db.Column(db.String(100))
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id', ondelete='SET NULL'))
    # 自定义字段 - JSON 格式存储
    custom_fields = db.Column(db.JSON, default=dict)
    password_changed = db.Column(db.Boolean, default=True)
    allow_quick_login = db.Column(db.Boolean, default=True)
    can_manage = db.Column(db.Boolean, default=False)  # 是否有管理权限（发布任务、管理作业）
    email_verified = db.Column(db.Boolean, default=False)
    profile_completed = db.Column(db.Boolean, default=False)
    reset_token = db.Column(db.String(100))
    reset_token_expires = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    submissions = db.relationship('Submission', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def generate_reset_token(self):
        """生成密码重置令牌"""
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        return self.reset_token
    
    def verify_reset_token(self, token):
        """验证重置令牌"""
        if not self.reset_token or self.reset_token != token:
            return False
        if not self.reset_token_expires or datetime.utcnow() > self.reset_token_expires:
            return False
        return True
    
    def clear_reset_token(self):
        """清除重置令牌"""
        self.reset_token = None
        self.reset_token_expires = None
    
    # Relationships
    submissions = db.relationship('Submission', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_custom_field(self, field_name, default=''):
        """获取自定义字段值"""
        if self.custom_fields:
            return self.custom_fields.get(field_name, default)
        return default
    
    def set_custom_field(self, field_name, value):
        """设置自定义字段值"""
        if self.custom_fields is None:
            self.custom_fields = {}
        self.custom_fields[field_name] = value
    
    def get_naming_context(self):
        """获取用于文件命名的上下文变量"""
        context = {
            'student_id': self.student_id or '',
            'name': self.name or '',
            'email': self.email or '',
            'class': self.class_.name if self.class_ else '',
        }
        # 添加所有自定义字段
        if self.custom_fields:
            context.update(self.custom_fields)
        return context
    
    def to_dict(self, include_class=False):
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'student_id': self.student_id,
            'name': self.name,
            'class_id': self.class_id,
            'custom_fields': self.custom_fields or {},
            'password_changed': self.password_changed if self.password_changed is not None else True,
            'allow_quick_login': self.allow_quick_login if self.allow_quick_login is not None else True,
            'can_manage': self.can_manage if self.can_manage is not None else False,
            'email_verified': self.email_verified if self.email_verified is not None else False,
            'profile_completed': self.profile_completed if self.profile_completed is not None else False,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_class and self.class_:
            data['class_name'] = self.class_.name
        return data
