from app import db
from datetime import datetime

class CustomField(db.Model):
    """自定义字段定义表 - 管理员可以定义学生需要填写的额外字段"""
    __tablename__ = 'custom_fields'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(50), unique=True, nullable=False)  # 字段名（英文，用于命名规则）
    label = db.Column(db.String(100), nullable=False)  # 显示名称（中文）
    field_type = db.Column(db.String(20), default='text')  # text, select, number
    options = db.Column(db.JSON)  # 如果是 select 类型，存储选项列表
    required = db.Column(db.Boolean, default=False)  # 是否必填
    placeholder = db.Column(db.String(200))  # 输入提示
    sort_order = db.Column(db.Integer, default=0)  # 排序顺序
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'label': self.label,
            'field_type': self.field_type,
            'options': self.options or [],
            'required': self.required,
            'placeholder': self.placeholder,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
