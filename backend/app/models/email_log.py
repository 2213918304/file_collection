from app import db
from datetime import datetime

class EmailLog(db.Model):
    __tablename__ = 'email_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id', ondelete='SET NULL'))
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    recipient_email = db.Column(db.String(100))
    subject = db.Column(db.String(200))
    status = db.Column(db.String(20))  # 'sent' | 'failed'
    error_message = db.Column(db.Text)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    task = db.relationship('Task', backref='email_logs')
    recipient = db.relationship('User', backref='email_logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'recipient_id': self.recipient_id,
            'recipient_email': self.recipient_email,
            'subject': self.subject,
            'status': self.status,
            'error_message': self.error_message,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None
        }
