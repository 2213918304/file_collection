from flask import Blueprint, jsonify
from datetime import datetime, timedelta
from sqlalchemy import func
from app import db
from app.models import Task, User, Submission, Class
from app.utils.decorators import admin_required

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('', methods=['GET'])
@admin_required
def get_dashboard():
    """获取仪表盘数据"""
    today = datetime.now().date()
    
    # 统计数据
    active_tasks = Task.query.filter(Task.deadline >= datetime.now()).count()
    total_students = User.query.filter_by(role='student').count()
    today_submissions = Submission.query.filter(
        func.date(Submission.submitted_at) == today
    ).count()
    total_classes = Class.query.count()
    
    # 最近任务
    recent_tasks = Task.query.order_by(Task.created_at.desc()).limit(5).all()
    
    # 最近提交
    recent_submissions = Submission.query.order_by(
        Submission.submitted_at.desc()
    ).limit(5).all()
    
    return jsonify({
        'stats': {
            'active_tasks': active_tasks,
            'total_students': total_students,
            'today_submissions': today_submissions,
            'total_classes': total_classes
        },
        'recent_tasks': [{
            'id': t.id,
            'title': t.title,
            'deadline': t.deadline.isoformat() if t.deadline else None,
            'is_overdue': t.deadline < datetime.now() if t.deadline else False
        } for t in recent_tasks],
        'recent_submissions': [{
            'id': s.id,
            'submitted_at': s.submitted_at.isoformat() if s.submitted_at else None,
            'user': {'name': s.user.name if s.user else '未知'},
            'task': {'title': s.task.title if s.task else '未知'}
        } for s in recent_submissions]
    })
