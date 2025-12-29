from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Task, Class, User, Submission
from app.utils.decorators import admin_required, manager_required, get_current_user
from datetime import datetime
import zipfile
import io
import os

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('', methods=['GET'])
@jwt_required()
def get_tasks():
    """获取任务列表"""
    user = get_current_user()
    class_id = request.args.get('class_id', type=int)
    view_mode = request.args.get('mode', '')  # 'manage' 表示查看自己创建的任务
    
    query = Task.query
    
    if user.role == 'student':
        if view_mode == 'manage' and user.can_manage:
            # 管理模式：有管理权限的学生查看自己创建的任务
            query = query.filter(Task.created_by == user.id)
        else:
            # 普通模式：学生查看自己班级的任务
            if user.class_id:
                query = query.join(Task.classes).filter(Class.id == user.class_id)
            else:
                # 没有班级的学生看不到任何任务
                return jsonify([])
    elif class_id:
        # 管理员可以按班级筛选
        query = query.join(Task.classes).filter(Class.id == class_id)
    
    tasks = query.order_by(Task.deadline.asc()).all()
    return jsonify([t.to_dict(include_classes=True) for t in tasks])

@tasks_bp.route('', methods=['POST'])
@jwt_required()
@manager_required
def create_task():
    """创建任务"""
    data = request.get_json()
    user = get_current_user()
    
    # 验证必填字段
    if not data.get('title'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '任务标题不能为空'}}), 400
    if not data.get('deadline'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '截止时间不能为空'}}), 400
    if not data.get('class_ids'):
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '请选择目标班级'}}), 400
    
    # 解析截止时间
    try:
        deadline = datetime.fromisoformat(data['deadline'].replace('Z', '+00:00'))
    except:
        return jsonify({'error': {'code': 'INVALID_DATE', 'message': '截止时间格式错误'}}), 400
    
    # 获取班级
    classes = Class.query.filter(Class.id.in_(data['class_ids'])).all()
    if len(classes) != len(data['class_ids']):
        return jsonify({'error': {'code': 'CLASS_NOT_FOUND', 'message': '部分班级不存在'}}), 400
    
    task = Task(
        title=data['title'],
        description=data.get('description', ''),
        deadline=deadline,
        naming_rule=data.get('naming_rule', '{class}_{student_id}_{name}'),
        allowed_formats=data.get('allowed_formats', []),
        max_file_size=data.get('max_file_size', 10485760),
        max_total_size=data.get('max_total_size', 104857600),
        file_mode=data.get('file_mode', 'single'),
        file_slots=data.get('file_slots', []),
        enable_naming=data.get('enable_naming', True),
        created_by=user.id
    )
    task.classes = classes
    
    db.session.add(task)
    db.session.commit()
    
    return jsonify(task.to_dict(include_classes=True)), 201

@tasks_bp.route('/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    """获取任务详情"""
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    return jsonify(task.to_dict(include_classes=True))

@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
@manager_required
def update_task(task_id):
    """更新任务"""
    user = get_current_user()
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 有管理权限的学生只能编辑自己创建的任务
    if user.role == 'student' and task.created_by != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '只能编辑自己创建的任务'}}), 403
    
    data = request.get_json()
    
    if data.get('title'):
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if data.get('deadline'):
        try:
            task.deadline = datetime.fromisoformat(data['deadline'].replace('Z', '+00:00'))
        except:
            return jsonify({'error': {'code': 'INVALID_DATE', 'message': '截止时间格式错误'}}), 400
    if data.get('naming_rule'):
        task.naming_rule = data['naming_rule']
    if 'allowed_formats' in data:
        task.allowed_formats = data['allowed_formats']
    if data.get('max_file_size'):
        task.max_file_size = data['max_file_size']
    if data.get('max_total_size'):
        task.max_total_size = data['max_total_size']
    if 'file_mode' in data:
        task.file_mode = data['file_mode']
    if 'file_slots' in data:
        task.file_slots = data['file_slots']
    if 'enable_naming' in data:
        task.enable_naming = data['enable_naming']
    if data.get('class_ids'):
        classes = Class.query.filter(Class.id.in_(data['class_ids'])).all()
        task.classes = classes
    
    db.session.commit()
    return jsonify(task.to_dict(include_classes=True))

@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
@manager_required
def delete_task(task_id):
    """删除任务"""
    user = get_current_user()
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 有管理权限的学生只能删除自己创建的任务
    if user.role == 'student' and task.created_by != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '只能删除自己创建的任务'}}), 403
    
    db.session.delete(task)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})

@tasks_bp.route('/<int:task_id>/statistics', methods=['GET'])
@jwt_required()
@manager_required
def get_task_statistics(task_id):
    """获取任务统计"""
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 获取目标班级的所有学生
    class_ids = [c.id for c in task.classes]
    all_students = User.query.filter(
        User.class_id.in_(class_ids),
        User.role == 'student'
    ).all()
    total_students = len(all_students)
    
    # 获取提交记录
    submissions = Submission.query.filter_by(task_id=task_id).all()
    
    # 按用户分组提交记录
    user_submissions = {}
    for s in submissions:
        if s.user_id not in user_submissions:
            user_submissions[s.user_id] = []
        user_submissions[s.user_id].append(s)
    
    # 构建已提交和未提交列表
    submitted_list = []
    not_submitted_list = []
    late_count = 0
    
    # 多文件模式：获取必填槽位
    required_slots = []
    if task.file_mode == 'multi' and task.file_slots:
        required_slots = [slot['name'] for slot in task.file_slots if slot.get('required')]
    
    for student in all_students:
        user_subs = user_submissions.get(student.id, [])
        
        if user_subs:
            # 有提交记录
            is_late = any(s.is_late for s in user_subs)
            if is_late:
                late_count += 1
            
            # 多文件模式：检查必填槽位完成情况
            slot_status = {}
            missing_required_slots = []
            if task.file_mode == 'multi' and task.file_slots:
                submitted_slots = {s.slot_name for s in user_subs if s.slot_name}
                for slot in task.file_slots:
                    slot_name = slot['name']
                    is_submitted = slot_name in submitted_slots
                    slot_status[slot_name] = is_submitted
                    if slot.get('required') and not is_submitted:
                        missing_required_slots.append(slot_name)
            
            # 构建提交信息
            submission_info = {
                'user_id': student.id,
                'student_id': student.student_id,
                'name': student.name,
                'email': student.email,
                'class_id': student.class_id,
                'class_name': student.class_.name if student.class_ else None,
                'custom_fields': student.custom_fields or {},
                'is_late': is_late,
                'submissions': [s.to_dict() for s in user_subs],
                'submission_count': len(user_subs)
            }
            
            if task.file_mode == 'multi':
                submission_info['slot_status'] = slot_status
                submission_info['missing_required_slots'] = missing_required_slots
                submission_info['is_complete'] = len(missing_required_slots) == 0
            
            submitted_list.append(submission_info)
        else:
            not_submitted_list.append({
                'id': student.id,
                'student_id': student.student_id,
                'name': student.name,
                'email': student.email,
                'class_id': student.class_id,
                'class_name': student.class_.name if student.class_ else None,
                'custom_fields': student.custom_fields or {}
            })
    
    # 按班级统计
    by_class = []
    for cls in task.classes:
        class_students = User.query.filter_by(class_id=cls.id, role='student').count()
        class_submitted = len([s for s in submitted_list if s.get('class_id') == cls.id])
        by_class.append({
            'class_id': cls.id,
            'class_name': cls.name,
            'total': class_students,
            'submitted': class_submitted,
            'not_submitted': class_students - class_submitted
        })
    
    result = {
        'total_count': total_students,
        'submitted_count': len(submitted_list),
        'not_submitted_count': len(not_submitted_list),
        'late_count': late_count,
        'submitted': submitted_list,
        'not_submitted': not_submitted_list,
        'by_class': by_class,
        'file_mode': task.file_mode or 'single',
        'file_slots': task.file_slots or []
    }
    
    return jsonify(result)

@tasks_bp.route('/<int:task_id>/submissions', methods=['GET'])
@jwt_required()
@admin_required
def get_task_submissions(task_id):
    """获取任务提交列表"""
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    class_id = request.args.get('class_id', type=int)
    status = request.args.get('status')  # submitted, not_submitted, late
    
    # 获取目标班级的所有学生
    class_ids = [c.id for c in task.classes]
    if class_id:
        class_ids = [class_id]
    
    students = User.query.filter(
        User.class_id.in_(class_ids),
        User.role == 'student'
    ).all()
    
    # 获取提交记录
    submissions_map = {s.user_id: s for s in Submission.query.filter_by(task_id=task_id).all()}
    
    result = []
    for student in students:
        submission = submissions_map.get(student.id)
        if submission:
            item = submission.to_dict(include_user=True)
            item['status'] = 'late' if submission.is_late else 'submitted'
        else:
            item = {
                'user_id': student.id,
                'student_id': student.student_id,
                'name': student.name,
                'email': student.email,
                'class_id': student.class_id,
                'class_name': student.class_.name if student.class_ else None,
                'custom_fields': student.custom_fields or {},
                'status': 'not_submitted'
            }
        
        # 按状态筛选
        if status and item['status'] != status:
            continue
        
        result.append(item)
    
    return jsonify(result)

@tasks_bp.route('/<int:task_id>/download', methods=['GET'])
@jwt_required()
@manager_required
def download_all_submissions(task_id):
    """批量下载所有提交"""
    from app.services.package_service import create_package, get_package_modes
    
    user = get_current_user()
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 有管理权限的学生只能下载自己创建的任务
    if user.role == 'student' and task.created_by != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '只能下载自己创建的任务'}}), 403
    
    # 获取打包模式
    mode = request.args.get('mode', 'by_student')
    
    try:
        memory_file, filename = create_package(task_id, mode)
    except ValueError as e:
        return jsonify({'error': {'code': 'PACKAGE_ERROR', 'message': str(e)}}), 400
    
    return send_file(
        memory_file,
        mimetype='application/zip',
        as_attachment=True,
        download_name=filename
    )


@tasks_bp.route('/<int:task_id>/package-modes', methods=['GET'])
@jwt_required()
@manager_required
def get_task_package_modes(task_id):
    """获取可用的打包模式"""
    from app.services.package_service import get_package_modes
    
    user = get_current_user()
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 有管理权限的学生只能查看自己创建的任务
    if user.role == 'student' and task.created_by != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权访问'}}), 403
    
    modes = get_package_modes()
    
    # 如果是单文件模式，移除"按槽位分目录"选项
    if task.file_mode != 'multi':
        modes = [m for m in modes if m['key'] != 'by_slot']
    
    return jsonify(modes)
