from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.models import Task, User, Submission, EmailTemplate
from app.services.email_service import send_reminder_emails, get_default_reminder_template, send_batch_reminder
from app.utils.decorators import admin_required

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.route('/remind', methods=['POST'])
@jwt_required()
@admin_required
def send_reminder():
    """发送提醒邮件"""
    data = request.get_json()
    
    task_id = data.get('task_id')
    if not task_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '缺少任务 ID'}}), 400
    
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 获取目标学生
    student_ids = data.get('student_ids')
    if student_ids:
        # 发送给指定学生
        students = User.query.filter(User.id.in_(student_ids)).all()
    else:
        # 发送给所有未交学生
        class_ids = [c.id for c in task.classes]
        all_students = User.query.filter(
            User.class_id.in_(class_ids),
            User.role == 'student'
        ).all()
        
        # 获取已提交的学生 ID
        submitted_ids = {s.user_id for s in Submission.query.filter_by(task_id=task_id).all()}
        
        # 筛选未提交的学生
        students = [s for s in all_students if s.id not in submitted_ids]
    
    if not students:
        return jsonify({'sent': 0, 'failed': 0, 'message': '没有需要提醒的学生'})
    
    # 获取邮件模板
    template_id = data.get('template_id')
    if template_id:
        template = EmailTemplate.query.get(template_id)
        if template:
            subject = template.subject
            body = template.body
        else:
            subject, body = get_default_reminder_template()
    else:
        subject, body = get_default_reminder_template()
    
    # 发送邮件
    result = send_reminder_emails(task, students, subject, body)
    
    return jsonify(result)

@notifications_bp.route('/templates', methods=['GET'])
@jwt_required()
@admin_required
def get_templates():
    """获取邮件模板列表"""
    templates = EmailTemplate.query.all()
    return jsonify([t.to_dict() for t in templates])

@notifications_bp.route('/templates', methods=['POST'])
@jwt_required()
@admin_required
def create_template():
    """创建邮件模板"""
    data = request.get_json()
    
    if not data.get('name') or not data.get('subject') or not data.get('body'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '模板名称、标题和内容不能为空'}}), 400
    
    # 如果设为默认，先取消同场景的其他默认模板
    scene = data.get('scene', 'custom')
    is_default = data.get('is_default', False)
    if is_default:
        EmailTemplate.query.filter_by(scene=scene, is_default=True).update({'is_default': False})
    
    template = EmailTemplate(
        name=data['name'],
        subject=data['subject'],
        body=data['body'],
        scene=scene,
        is_default=is_default
    )
    db.session.add(template)
    db.session.commit()
    
    return jsonify(template.to_dict()), 201

@notifications_bp.route('/templates/<int:template_id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_template(template_id):
    """更新邮件模板"""
    template = EmailTemplate.query.get(template_id)
    if not template:
        return jsonify({'error': {'code': 'TEMPLATE_NOT_FOUND', 'message': '模板不存在'}}), 404
    
    data = request.get_json()
    
    if data.get('name'):
        template.name = data['name']
    if data.get('subject'):
        template.subject = data['subject']
    if data.get('body'):
        template.body = data['body']
    if 'scene' in data:
        template.scene = data['scene']
    if 'is_default' in data:
        # 如果设为默认，先取消同场景的其他默认模板
        if data['is_default']:
            EmailTemplate.query.filter(
                EmailTemplate.scene == template.scene,
                EmailTemplate.id != template.id,
                EmailTemplate.is_default == True
            ).update({'is_default': False})
        template.is_default = data['is_default']
    
    db.session.commit()
    return jsonify(template.to_dict())

@notifications_bp.route('/templates/<int:template_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_template(template_id):
    """删除邮件模板"""
    template = EmailTemplate.query.get(template_id)
    if not template:
        return jsonify({'error': {'code': 'TEMPLATE_NOT_FOUND', 'message': '模板不存在'}}), 404
    
    db.session.delete(template)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})

@notifications_bp.route('/send', methods=['POST'])
@jwt_required()
@admin_required
def send_email():
    """发送邮件"""
    data = request.get_json()
    
    template_id = data.get('template_id')
    task_id = data.get('task_id')
    target = data.get('target', 'not_submitted')  # not_submitted, submitted, all
    
    if not template_id or not task_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '请选择模板和任务'}}), 400
    
    template = EmailTemplate.query.get(template_id)
    if not template:
        return jsonify({'error': {'code': 'TEMPLATE_NOT_FOUND', 'message': '模板不存在'}}), 404
    
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 获取目标班级的所有学生
    class_ids = [c.id for c in task.classes]
    all_students = User.query.filter(
        User.class_id.in_(class_ids),
        User.role == 'student'
    ).all()
    
    # 获取已提交的学生 ID
    submitted_ids = {s.user_id for s in Submission.query.filter_by(task_id=task_id).all()}
    
    # 根据目标筛选学生
    if target == 'not_submitted':
        students = [s for s in all_students if s.id not in submitted_ids]
    elif target == 'submitted':
        students = [s for s in all_students if s.id in submitted_ids]
    else:
        students = all_students
    
    if not students:
        return jsonify({'sent': 0, 'failed': 0, 'message': '没有符合条件的学生'})
    
    # 发送邮件
    result = send_reminder_emails(task, students, template.subject, template.body)
    
    return jsonify(result)

@notifications_bp.route('/test-send', methods=['POST'])
@jwt_required()
@admin_required
def test_send_email():
    """测试发送邮件"""
    from app.services.email_service import send_single_email, get_smtp_config
    
    data = request.get_json()
    
    email = data.get('email')
    subject = data.get('subject')
    body = data.get('body')
    task_id = data.get('task_id')
    
    if not email or not subject or not body:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '请填写完整信息'}}), 400
    
    # 检查 SMTP 配置
    smtp_config = get_smtp_config()
    if not smtp_config['host'] or not smtp_config['user']:
        return jsonify({'error': {'code': 'SMTP_NOT_CONFIGURED', 'message': 'SMTP 配置不完整，请先配置邮件服务器'}}), 400
    
    # 准备测试数据
    test_data = {
        'student_name': '测试学生',
        'student_id': '2024001',
        'class_name': '测试班级',
        'task_name': '测试任务',
        'deadline': '2026-12-31 23:59:59',
        'submit_status': '未提交'
    }
    
    # 如果指定了任务，使用真实任务数据
    if task_id:
        task = Task.query.get(task_id)
        if task:
            test_data['task_name'] = task.title
            test_data['deadline'] = task.deadline.strftime('%Y-%m-%d %H:%M:%S') if task.deadline else ''
    
    # 替换变量
    final_subject = subject
    final_body = body
    for key, value in test_data.items():
        final_subject = final_subject.replace('{' + key + '}', value)
        final_body = final_body.replace('{' + key + '}', value)
    
    # 发送邮件
    success, error_msg = send_single_email(email, final_subject, final_body)
    
    if success:
        return jsonify({'message': '测试邮件已发送'})
    else:
        return jsonify({'error': {'code': 'SEND_FAILED', 'message': error_msg or '邮件发送失败'}}), 400
