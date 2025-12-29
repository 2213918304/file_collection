from app import db
from datetime import datetime

class EmailTemplate(db.Model):
    __tablename__ = 'email_templates'
    
    # 场景类型常量
    SCENE_SUBMIT_SUCCESS = 'submit_success'  # 提交成功通知
    SCENE_REMINDER = 'reminder'  # 提醒未提交
    SCENE_DEADLINE_CHANGE = 'deadline_change'  # 截止时间变更
    SCENE_REJECTION = 'rejection'  # 作业打回通知
    SCENE_CUSTOM = 'custom'  # 自定义
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    scene = db.Column(db.String(50), default='custom')  # 场景类型
    is_default = db.Column(db.Boolean, default=False)  # 是否为默认模板
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'subject': self.subject,
            'body': self.body,
            'scene': self.scene,
            'is_default': self.is_default,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @classmethod
    def get_default_for_scene(cls, scene: str):
        """获取指定场景的默认模板"""
        return cls.query.filter_by(scene=scene, is_default=True).first()
