from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Submission, Task, User
from app.services.naming_service import apply_naming_rule
from app.utils.decorators import get_current_user
from datetime import datetime
import os
import uuid

submissions_bp = Blueprint('submissions', __name__)

def allowed_file(filename, allowed_formats):
    """检查文件格式是否允许"""
    if not allowed_formats:
        return True
    ext = os.path.splitext(filename)[1].lower()
    return ext in allowed_formats

@submissions_bp.route('', methods=['POST'])
@jwt_required()
def upload_submission():
    """上传文件（单文件）"""
    user = get_current_user()
    
    if user.role != 'student':
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '只有学生可以提交作业'}}), 403
    
    # 获取任务 ID
    task_id = request.form.get('task_id', type=int)
    if not task_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '缺少任务 ID'}}), 400
    
    # 获取槽位名称（多文件模式）
    slot_name = request.form.get('slot_name')
    
    # 获取任务
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 检查学生是否属于任务目标班级
    task_class_ids = [c.id for c in task.classes]
    if user.class_id not in task_class_ids:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '您不在此任务的目标班级中'}}), 403
    
    # 获取文件
    if 'file' not in request.files:
        return jsonify({'error': {'code': 'MISSING_FILE', 'message': '请选择文件'}}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': {'code': 'MISSING_FILE', 'message': '请选择文件'}}), 400
    
    # 多文件模式：验证槽位
    allowed_formats = task.allowed_formats
    if task.file_mode == 'multi':
        if not slot_name:
            return jsonify({'error': {'code': 'MISSING_SLOT', 'message': '多文件模式需要选择文件槽位'}}), 400
        
        slot = task.get_slot_by_name(slot_name)
        if not slot:
            return jsonify({'error': {'code': 'INVALID_SLOT', 'message': f'无效的槽位名称：{slot_name}'}}), 400
        
        # 使用槽位的格式限制
        if slot.get('allowed_formats'):
            allowed_formats = slot['allowed_formats']
    
    # 检查文件格式
    if not allowed_file(file.filename, allowed_formats):
        return jsonify({
            'error': {
                'code': 'FILE_FORMAT_NOT_ALLOWED',
                'message': f'不支持的文件格式，允许的格式：{", ".join(allowed_formats)}',
                'details': {
                    'allowed_formats': allowed_formats,
                    'received_format': os.path.splitext(file.filename)[1].lower()
                }
            }
        }), 415
    
    # 检查文件大小
    file.seek(0, 2)  # 移动到文件末尾
    file_size = file.tell()
    file.seek(0)  # 移回开头
    
    if file_size > task.max_file_size:
        return jsonify({
            'error': {
                'code': 'FILE_TOO_LARGE',
                'message': f'文件过大，最大允许 {task.max_file_size / 1024 / 1024:.1f} MB',
                'details': {
                    'max_size': task.max_file_size,
                    'received_size': file_size
                }
            }
        }), 413
    
    # 检查总大小限制
    max_total_size = task.max_total_size or 104857600  # 默认100MB
    existing_submissions = Submission.query.filter_by(task_id=task_id, user_id=user.id).all()
    current_total = sum(s.file_size or 0 for s in existing_submissions)
    
    if current_total + file_size > max_total_size:
        return jsonify({
            'error': {
                'code': 'TOTAL_SIZE_EXCEEDED',
                'message': f'超出总大小限制，最大允许 {max_total_size / 1024 / 1024:.1f} MB，当前已用 {current_total / 1024 / 1024:.1f} MB',
                'details': {
                    'max_total_size': max_total_size,
                    'current_total': current_total,
                    'new_file_size': file_size
                }
            }
        }), 413
    
    # 生成重命名后的文件名
    user_context = user.get_naming_context()
    from app.models.submission import get_china_now
    submit_time = get_china_now()
    
    # 检查是否启用命名规则
    enable_naming = task.enable_naming if hasattr(task, 'enable_naming') and task.enable_naming is not None else True
    
    if not enable_naming:
        # 不启用命名规则，使用原文件名
        renamed_filename = file.filename
    elif task.file_mode == 'multi' and slot_name:
        # 多文件模式：使用槽位命名规则
        slot = task.get_slot_by_name(slot_name)
        slot_naming_rule = slot.get('naming_rule') if slot else None
        _, ext = os.path.splitext(file.filename)
        if slot_naming_rule:
            # 槽位有命名规则
            renamed_filename = apply_naming_rule(
                slot_naming_rule,
                user_context,
                task.title,
                file.filename,
                submit_time
            )
        else:
            # 槽位没有命名规则，使用原文件名
            renamed_filename = file.filename
    else:
        # 单文件模式：使用任务命名规则
        renamed_filename = apply_naming_rule(
            task.naming_rule,
            user_context,
            task.title,
            file.filename,
            submit_time
        )
    
    # 检查是否迟交
    is_late = submit_time > task.deadline
    
    # 保存文件
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    task_folder = os.path.join(upload_folder, f'task_{task_id}')
    if not os.path.exists(task_folder):
        os.makedirs(task_folder)
    
    # 使用 UUID 避免文件名冲突
    unique_id = uuid.uuid4().hex[:8]
    safe_filename = f'{unique_id}_{renamed_filename}'
    file_path = os.path.join(task_folder, safe_filename)
    
    # 检查是否已有相同槽位的提交（多文件模式）或相同文件名的提交（单文件模式）
    if task.file_mode == 'multi' and slot_name:
        existing = Submission.query.filter_by(
            task_id=task_id, 
            user_id=user.id,
            slot_name=slot_name
        ).first()
    else:
        existing = Submission.query.filter_by(
            task_id=task_id, 
            user_id=user.id,
            original_filename=file.filename
        ).first()
    
    if existing:
        # 更新已有的提交
        if os.path.exists(existing.file_path):
            try:
                os.remove(existing.file_path)
            except:
                pass
        
        existing.original_filename = file.filename
        existing.renamed_filename = renamed_filename
        existing.file_path = file_path
        existing.file_size = file_size
        existing.slot_name = slot_name
        existing.is_late = is_late
        existing.submitted_at = submit_time
        submission = existing
    else:
        # 创建新记录
        submission = Submission(
            task_id=task_id,
            user_id=user.id,
            original_filename=file.filename,
            renamed_filename=renamed_filename,
            file_path=file_path,
            file_size=file_size,
            slot_name=slot_name,
            is_late=is_late,
            submitted_at=submit_time
        )
        db.session.add(submission)
    
    # 保存文件
    file.save(file_path)
    db.session.commit()
    
    # 单文件模式发送提交成功通知邮件
    if task.file_mode != 'multi':
        try:
            from app.services.email_service import send_submission_notification
            file_count = Submission.query.filter_by(task_id=task_id, user_id=user.id).count()
            send_submission_notification(user, task, file_count)
        except Exception as e:
            print(f"发送提交通知邮件失败: {e}")
    
    return jsonify(submission.to_dict()), 201


@submissions_bp.route('/batch', methods=['POST'])
@jwt_required()
def upload_batch_submission():
    """批量上传文件（多文件模式，一次性上传多个槽位的文件，只发一封邮件）"""
    user = get_current_user()
    
    if user.role != 'student':
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '只有学生可以提交作业'}}), 403
    
    # 获取任务 ID
    task_id = request.form.get('task_id', type=int)
    if not task_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '缺少任务 ID'}}), 400
    
    # 获取任务
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 检查学生是否属于任务目标班级
    task_class_ids = [c.id for c in task.classes]
    if user.class_id not in task_class_ids:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '您不在此任务的目标班级中'}}), 403
    
    # 获取文件列表和槽位名称列表
    files = request.files.getlist('files')
    slot_names = request.form.getlist('slot_names')
    
    if not files or len(files) == 0:
        return jsonify({'error': {'code': 'MISSING_FILE', 'message': '请选择文件'}}), 400
    
    if len(files) != len(slot_names):
        return jsonify({'error': {'code': 'INVALID_REQUEST', 'message': '文件数量与槽位数量不匹配'}}), 400
    
    # 准备上传
    from app.models.submission import get_china_now
    submit_time = get_china_now()
    user_context = user.get_naming_context()
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    task_folder = os.path.join(upload_folder, f'task_{task_id}')
    if not os.path.exists(task_folder):
        os.makedirs(task_folder)
    
    # 检查是否启用命名规则
    enable_naming = task.enable_naming if hasattr(task, 'enable_naming') and task.enable_naming is not None else True
    
    # 检查是否迟交
    is_late = submit_time > task.deadline
    
    results = []
    
    for i, (file, slot_name) in enumerate(zip(files, slot_names)):
        if file.filename == '':
            continue
        
        # 验证槽位
        slot = task.get_slot_by_name(slot_name)
        if not slot:
            return jsonify({'error': {'code': 'INVALID_SLOT', 'message': f'无效的槽位名称：{slot_name}'}}), 400
        
        # 获取允许的格式
        allowed_formats = slot.get('allowed_formats') if slot.get('allowed_formats') else task.allowed_formats
        
        # 检查文件格式
        if not allowed_file(file.filename, allowed_formats):
            return jsonify({
                'error': {
                    'code': 'FILE_FORMAT_NOT_ALLOWED',
                    'message': f'槽位 {slot_name} 不支持的文件格式',
                    'details': {
                        'slot_name': slot_name,
                        'allowed_formats': allowed_formats,
                        'received_format': os.path.splitext(file.filename)[1].lower()
                    }
                }
            }), 415
        
        # 检查文件大小
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > task.max_file_size:
            return jsonify({
                'error': {
                    'code': 'FILE_TOO_LARGE',
                    'message': f'文件 {file.filename} 过大，最大允许 {task.max_file_size / 1024 / 1024:.1f} MB'
                }
            }), 413
        
        # 生成重命名后的文件名
        if not enable_naming:
            renamed_filename = file.filename
        else:
            slot_naming_rule = slot.get('naming_rule') if slot else None
            if slot_naming_rule:
                renamed_filename = apply_naming_rule(
                    slot_naming_rule,
                    user_context,
                    task.title,
                    file.filename,
                    submit_time
                )
            else:
                renamed_filename = file.filename
        
        # 使用 UUID 避免文件名冲突
        unique_id = uuid.uuid4().hex[:8]
        safe_filename = f'{unique_id}_{renamed_filename}'
        file_path = os.path.join(task_folder, safe_filename)
        
        # 检查是否已有相同槽位的提交
        existing = Submission.query.filter_by(
            task_id=task_id, 
            user_id=user.id,
            slot_name=slot_name
        ).first()
        
        if existing:
            # 更新已有的提交
            if os.path.exists(existing.file_path):
                try:
                    os.remove(existing.file_path)
                except:
                    pass
            
            existing.original_filename = file.filename
            existing.renamed_filename = renamed_filename
            existing.file_path = file_path
            existing.file_size = file_size
            existing.is_late = is_late
            existing.submitted_at = submit_time
            submission = existing
        else:
            # 创建新记录
            submission = Submission(
                task_id=task_id,
                user_id=user.id,
                original_filename=file.filename,
                renamed_filename=renamed_filename,
                file_path=file_path,
                file_size=file_size,
                slot_name=slot_name,
                is_late=is_late,
                submitted_at=submit_time
            )
            db.session.add(submission)
        
        # 保存文件
        file.save(file_path)
        results.append(submission)
    
    db.session.commit()
    
    # 批量上传完成后，发送一封邮件通知
    try:
        from app.services.email_service import send_submission_notification
        file_count = Submission.query.filter_by(task_id=task_id, user_id=user.id).count()
        send_submission_notification(user, task, file_count)
    except Exception as e:
        print(f"发送提交通知邮件失败: {e}")
    
    return jsonify([s.to_dict() for s in results]), 201

@submissions_bp.route('/my', methods=['GET'])
@jwt_required()
def get_my_submissions():
    """获取我的提交记录"""
    user = get_current_user()
    
    submissions = Submission.query.filter_by(user_id=user.id).all()
    return jsonify([s.to_dict(include_task=True) for s in submissions])

@submissions_bp.route('/<int:submission_id>/download', methods=['GET'])
@jwt_required()
def download_submission(submission_id):
    """下载提交的文件"""
    user = get_current_user()
    submission = Submission.query.get(submission_id)
    
    if not submission:
        return jsonify({'error': {'code': 'SUBMISSION_NOT_FOUND', 'message': '提交记录不存在'}}), 404
    
    # 检查权限：只有本人或管理员可以下载
    if user.role != 'admin' and submission.user_id != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权下载此文件'}}), 403
    
    # 获取文件路径（处理相对路径）
    file_path = submission.file_path
    if not os.path.isabs(file_path):
        # 项目根目录是 backend/，__file__ 是 app/routes/submissions.py
        # 需要向上3级：routes -> app -> backend
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        file_path = os.path.join(base_dir, file_path)
    
    if not os.path.exists(file_path):
        return jsonify({'error': {'code': 'FILE_NOT_FOUND', 'message': '文件不存在'}}), 404
    
    return send_file(
        file_path,
        as_attachment=True,
        download_name=submission.renamed_filename
    )

@submissions_bp.route('/<int:submission_id>/preview', methods=['GET'])
@jwt_required()
def preview_submission(submission_id):
    """预览提交的文件（不强制下载）"""
    user = get_current_user()
    submission = Submission.query.get(submission_id)
    
    if not submission:
        return jsonify({'error': {'code': 'SUBMISSION_NOT_FOUND', 'message': '提交记录不存在'}}), 404
    
    # 检查权限：只有本人或管理员可以预览
    if user.role != 'admin' and submission.user_id != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权预览此文件'}}), 403
    
    # 获取文件路径（处理相对路径）
    file_path = submission.file_path
    if not os.path.isabs(file_path):
        # 项目根目录是 backend/，__file__ 是 app/routes/submissions.py
        # 需要向上3级：routes -> app -> backend
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        file_path = os.path.join(base_dir, file_path)
    
    if not os.path.exists(file_path):
        return jsonify({'error': {'code': 'FILE_NOT_FOUND', 'message': '文件不存在'}}), 404
    
    # 尝试使用预览服务转换
    from app.services.preview_service import get_preview
    content, mimetype = get_preview(file_path, submission.renamed_filename)
    
    if content is not None:
        # 返回转换后的内容
        from flask import Response
        return Response(content, mimetype=mimetype)
    
    # 获取文件MIME类型
    import mimetypes
    mimetype, _ = mimetypes.guess_type(submission.renamed_filename)
    if not mimetype:
        mimetype = 'application/octet-stream'
    
    return send_file(
        file_path,
        mimetype=mimetype,
        as_attachment=False,
        download_name=submission.renamed_filename
    )

@submissions_bp.route('/<int:submission_id>', methods=['DELETE'])
@jwt_required()
def delete_submission(submission_id):
    """删除提交的文件"""
    user = get_current_user()
    submission = Submission.query.get(submission_id)
    
    if not submission:
        return jsonify({'error': {'code': 'SUBMISSION_NOT_FOUND', 'message': '提交记录不存在'}}), 404
    
    # 检查权限：只有本人或管理员可以删除
    if user.role != 'admin' and submission.user_id != user.id:
        return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权删除此文件'}}), 403
    
    # 删除文件
    if os.path.exists(submission.file_path):
        try:
            os.remove(submission.file_path)
        except:
            pass
    
    db.session.delete(submission)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})


@submissions_bp.route('/<int:submission_id>/reject', methods=['POST'])
@jwt_required()
def reject_submission(submission_id):
    """打回提交的作业（管理员或任务创建者）"""
    user = get_current_user()
    
    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({'error': {'code': 'SUBMISSION_NOT_FOUND', 'message': '提交记录不存在'}}), 404
    
    task = Task.query.get(submission.task_id)
    
    # 权限检查：管理员或任务创建者（有管理权限的学生）
    if user.role != 'admin':
        if not (user.can_manage and task and task.created_by == user.id):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权执行此操作'}}), 403
    
    # 获取打回理由
    data = request.get_json() or {}
    reason = data.get('reason', '')
    
    # 设置状态为已打回
    submission.status = 'rejected'
    db.session.commit()
    
    # 发送打回通知邮件
    try:
        student = User.query.get(submission.user_id)
        if student and student.email and task:
            from app.services.email_service import send_rejection_notification
            send_rejection_notification(student, task, submission, reason)
    except Exception as e:
        print(f"发送打回通知邮件失败: {e}")
    
    return jsonify({'message': '已打回', 'submission': submission.to_dict()})


@submissions_bp.route('/admin/<int:submission_id>', methods=['DELETE'])
@jwt_required()
def admin_delete_submission(submission_id):
    """管理员或任务创建者删除提交的文件"""
    user = get_current_user()
    
    submission = Submission.query.get(submission_id)
    if not submission:
        return jsonify({'error': {'code': 'SUBMISSION_NOT_FOUND', 'message': '提交记录不存在'}}), 404
    
    task = Task.query.get(submission.task_id)
    
    # 权限检查：管理员或任务创建者（有管理权限的学生）
    if user.role != 'admin':
        if not (user.can_manage and task and task.created_by == user.id):
            return jsonify({'error': {'code': 'FORBIDDEN', 'message': '无权执行此操作'}}), 403
    
    # 删除文件
    file_path = submission.file_path
    if not os.path.isabs(file_path):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        file_path = os.path.join(base_dir, file_path)
    
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except:
            pass
    
    db.session.delete(submission)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})
