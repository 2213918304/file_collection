from app import db
from datetime import datetime, timezone, timedelta

# 中国时区 UTC+8
CHINA_TZ = timezone(timedelta(hours=8))

def get_china_now():
    """获取中国时间"""
    return datetime.now(CHINA_TZ).replace(tzinfo=None)

class Submission(db.Model):
    __tablename__ = 'submissions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    renamed_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    slot_name = db.Column(db.String(100))  # 多文件模式时的槽位名称
    status = db.Column(db.String(20), default='normal')  # normal, rejected
    is_late = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime, default=get_china_now)
    
    def to_dict(self, include_user=False, include_task=False):
        data = {
            'id': self.id,
            'task_id': self.task_id,
            'user_id': self.user_id,
            'original_filename': self.original_filename,
            'renamed_filename': self.renamed_filename,
            'file_size': self.file_size,
            'slot_name': self.slot_name,
            'status': self.status or 'normal',
            'is_late': self.is_late,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None
        }
        if include_user and self.user:
            data['user'] = {
                'id': self.user.id,
                'name': self.user.name,
                'student_id': self.user.student_id,
                'class_id': self.user.class_id,
                'class_name': self.user.class_.name if self.user.class_ else None
            }
        if include_task and self.task:
            data['task'] = {
                'id': self.task.id,
                'title': self.task.title
            }
        return data
