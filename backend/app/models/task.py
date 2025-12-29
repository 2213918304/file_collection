from app import db
from datetime import datetime
import json

# Many-to-many relationship table
task_classes = db.Table('task_classes',
    db.Column('task_id', db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), primary_key=True),
    db.Column('class_id', db.Integer, db.ForeignKey('classes.id', ondelete='CASCADE'), primary_key=True)
)

class Task(db.Model):
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    deadline = db.Column(db.DateTime, nullable=False)
    naming_rule = db.Column(db.String(200), default='{class}_{student_id}_{name}')
    allowed_formats = db.Column(db.JSON)  # [".pdf", ".docx"]
    max_file_size = db.Column(db.Integer, default=10485760)  # 10MB 单文件限制
    max_total_size = db.Column(db.Integer, default=104857600)  # 100MB 总大小限制
    file_mode = db.Column(db.String(20), default='single')  # 'single' | 'multi'
    file_slots = db.Column(db.JSON)  # [{"name": "报告", "naming_rule": "报告", "allowed_formats": [".pdf"], "required": true}]
    enable_naming = db.Column(db.Boolean, default=True)  # 是否启用命名规则
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    classes = db.relationship('Class', secondary=task_classes, lazy='subquery',
                              backref=db.backref('tasks', lazy=True))
    submissions = db.relationship('Submission', backref='task', lazy='dynamic')
    creator = db.relationship('User', backref='created_tasks')
    
    def is_overdue(self):
        return datetime.utcnow() > self.deadline
    
    def get_slot_by_name(self, slot_name):
        """根据槽位名称获取槽位配置"""
        if not self.file_slots:
            return None
        for slot in self.file_slots:
            if slot.get('name') == slot_name:
                return slot
        return None
    
    def to_dict(self, include_classes=False):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'naming_rule': self.naming_rule,
            'allowed_formats': self.allowed_formats or [],
            'max_file_size': self.max_file_size,
            'max_total_size': self.max_total_size or 104857600,
            'file_mode': self.file_mode or 'single',
            'file_slots': self.file_slots or [],
            'enable_naming': self.enable_naming if self.enable_naming is not None else True,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_overdue': self.is_overdue()
        }
        if include_classes:
            data['classes'] = [{'id': c.id, 'name': c.name} for c in self.classes]
            data['class_ids'] = [c.id for c in self.classes]
        return data
