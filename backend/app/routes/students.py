from flask import Blueprint, request, jsonify, send_file
from app import db
from app.models import User, Class, Task, Submission, CustomField
from app.utils.decorators import admin_required
from openpyxl import Workbook, load_workbook
import io

students_bp = Blueprint('students', __name__)

@students_bp.route('/template', methods=['GET'])
def download_template():
    """下载导入模板"""
    # 获取自定义字段定义
    custom_fields = CustomField.query.order_by(CustomField.sort_order).all()
    
    wb = Workbook()
    ws = wb.active
    ws.title = '学生导入模板'
    
    # 表头
    headers = ['用户名', '密码', '邮箱', '学号', '姓名', '班级']
    headers.extend([f.label for f in custom_fields])
    ws.append(headers)
    
    # 示例数据
    example = ['zhangsan', '123456', 'zhangsan@example.com', '2024001', '张三', '计算机1班']
    example.extend(['示例值' for _ in custom_fields])
    ws.append(example)
    
    # 保存到内存
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='学生导入模板.xlsx'
    )

@students_bp.route('', methods=['GET'])
@admin_required
def get_students():
    """获取学生列表"""
    class_id = request.args.get('class_id', type=int)
    
    query = User.query.filter_by(role='student')
    if class_id:
        query = query.filter_by(class_id=class_id)
    
    students = query.all()
    return jsonify([s.to_dict(include_class=True) for s in students])

@students_bp.route('/<int:student_id>', methods=['PUT'])
@admin_required
def update_student(student_id):
    """更新学生信息"""
    student = User.query.get(student_id)
    if not student or student.role != 'student':
        return jsonify({'error': {'code': 'STUDENT_NOT_FOUND', 'message': '学生不存在'}}), 404
    
    data = request.get_json()
    
    if 'email' in data:
        student.email = data['email'] if data['email'] else None
    if 'student_id' in data:
        student.student_id = data['student_id']
    if 'name' in data:
        student.name = data['name']
    if 'class_id' in data:
        student.class_id = data['class_id']
    if 'allow_quick_login' in data:
        student.allow_quick_login = data['allow_quick_login']
    if 'can_manage' in data:
        student.can_manage = data['can_manage']
    if 'custom_fields' in data:
        student.custom_fields = data['custom_fields']
    
    db.session.commit()
    return jsonify(student.to_dict(include_class=True))

@students_bp.route('/<int:student_id>', methods=['DELETE'])
@admin_required
def delete_student(student_id):
    """删除学生"""
    student = User.query.get(student_id)
    if not student or student.role != 'student':
        return jsonify({'error': {'code': 'STUDENT_NOT_FOUND', 'message': '学生不存在'}}), 404
    
    # 删除学生的提交记录
    Submission.query.filter_by(user_id=student_id).delete()
    
    db.session.delete(student)
    db.session.commit()
    
    return jsonify({'message': '删除成功'})

@students_bp.route('/<int:student_id>/reset-password', methods=['POST'])
@admin_required
def reset_password(student_id):
    """重置学生密码为默认密码 123456"""
    student = User.query.get(student_id)
    if not student or student.role != 'student':
        return jsonify({'error': {'code': 'STUDENT_NOT_FOUND', 'message': '学生不存在'}}), 404
    
    student.set_password('123456')
    student.password_changed = False  # 标记需要修改密码
    db.session.commit()
    
    return jsonify({'message': '密码已重置为 123456'})


@students_bp.route('/<int:student_id>/submissions', methods=['GET'])
@admin_required
def get_student_submissions(student_id):
    """获取学生的所有提交记录"""
    student = User.query.get(student_id)
    if not student or student.role != 'student':
        return jsonify({'error': {'code': 'STUDENT_NOT_FOUND', 'message': '学生不存在'}}), 404
    
    submissions = Submission.query.filter_by(user_id=student_id).order_by(Submission.submitted_at.desc()).all()
    return jsonify([s.to_dict(include_task=True) for s in submissions])

@students_bp.route('/import', methods=['POST'])
@admin_required
def import_students():
    """批量导入学生"""
    if 'file' not in request.files:
        return jsonify({'error': {'code': 'MISSING_FILE', 'message': '请选择文件'}}), 400
    
    file = request.files['file']
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'error': {'code': 'INVALID_FORMAT', 'message': '请上传 Excel 文件'}}), 400
    
    # 获取重复处理方式: skip(跳过) 或 overwrite(覆盖)
    duplicate_action = request.form.get('duplicate_action', 'skip')
    
    try:
        wb = load_workbook(file)
        ws = wb.active
        
        # 获取自定义字段定义
        custom_fields = CustomField.query.all()
        custom_field_names = {f.label: f.name for f in custom_fields}
        
        # 读取表头
        headers = [cell.value for cell in ws[1]]
        
        # 列映射（只有用户名是必需的）
        all_cols = {'用户名': 'username', '密码': 'password', '邮箱': 'email', 
                    '学号': 'student_id', '姓名': 'name', '班级': 'class_name'}
        
        col_mapping = {}
        for i, header in enumerate(headers):
            if header in all_cols:
                col_mapping[all_cols[header]] = i
            elif header in custom_field_names:
                col_mapping[f'custom_{custom_field_names[header]}'] = i
        
        # 只验证用户名列是否存在
        if 'username' not in col_mapping:
            return jsonify({'error': {'code': 'MISSING_COLUMNS', 'message': '缺少必需列: 用户名'}}), 400
        
        # 导入数据
        imported = 0
        updated = 0
        skipped = 0
        errors = []
        
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                username = row[col_mapping['username']]
                if not username:
                    continue
                
                username = str(username).strip()
                
                # 检查用户是否已存在
                existing_user = User.query.filter_by(username=username).first()
                if existing_user:
                    if duplicate_action == 'skip':
                        skipped += 1
                        continue
                    elif duplicate_action == 'overwrite':
                        # 更新现有用户
                        user = existing_user
                        is_update = True
                    else:
                        skipped += 1
                        continue
                else:
                    user = User(username=username, role='student')
                    is_update = False
                
                # 获取班级（如果有）
                if 'class_name' in col_mapping and row[col_mapping['class_name']]:
                    class_name = str(row[col_mapping['class_name']]).strip()
                    cls = Class.query.filter_by(name=class_name).first()
                    if not cls:
                        # 自动创建班级
                        cls = Class(name=class_name)
                        db.session.add(cls)
                        db.session.flush()
                    user.class_id = cls.id
                
                # 设置其他字段（如果有值）
                if 'email' in col_mapping and row[col_mapping['email']]:
                    user.email = str(row[col_mapping['email']]).strip()
                
                if 'student_id' in col_mapping and row[col_mapping['student_id']]:
                    user.student_id = str(row[col_mapping['student_id']]).strip()
                
                if 'name' in col_mapping and row[col_mapping['name']]:
                    user.name = str(row[col_mapping['name']]).strip()
                
                # 设置密码（如果有，或者是新用户设置默认密码）
                if 'password' in col_mapping and row[col_mapping['password']]:
                    user.set_password(str(row[col_mapping['password']]))
                elif not is_update:
                    user.set_password('123456')  # 新用户默认密码
                
                # 获取自定义字段值
                custom_values = user.custom_fields or {}
                for key, idx in col_mapping.items():
                    if key.startswith('custom_'):
                        field_name = key[7:]  # 移除 'custom_' 前缀
                        if row[idx]:
                            custom_values[field_name] = str(row[idx])
                if custom_values:
                    user.custom_fields = custom_values
                
                if not is_update:
                    db.session.add(user)
                    imported += 1
                else:
                    updated += 1
                
            except Exception as e:
                errors.append(f'第 {row_num} 行: {str(e)}')
        
        db.session.commit()
        
        return jsonify({
            'imported': imported,
            'updated': updated,
            'skipped': skipped,
            'errors': errors
        })
        
    except Exception as e:
        return jsonify({'error': {'code': 'IMPORT_ERROR', 'message': str(e)}}), 500

@students_bp.route('/export-not-submitted', methods=['GET'])
@admin_required
def export_not_submitted():
    """导出未交名单"""
    task_id = request.args.get('task_id', type=int)
    if not task_id:
        return jsonify({'error': {'code': 'MISSING_FIELD', 'message': '缺少任务 ID'}}), 400
    
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': {'code': 'TASK_NOT_FOUND', 'message': '任务不存在'}}), 404
    
    # 获取目标班级的所有学生
    class_ids = [c.id for c in task.classes]
    students = User.query.filter(
        User.class_id.in_(class_ids),
        User.role == 'student'
    ).all()
    
    # 获取已提交的学生 ID
    submitted_user_ids = {s.user_id for s in Submission.query.filter_by(task_id=task_id).all()}
    
    # 筛选未提交的学生
    not_submitted = [s for s in students if s.id not in submitted_user_ids]
    
    # 获取自定义字段定义
    custom_fields = CustomField.query.order_by(CustomField.sort_order).all()
    
    # 创建 Excel
    wb = Workbook()
    ws = wb.active
    ws.title = '未交名单'
    
    # 表头
    headers = ['班级', '学号', '姓名', '邮箱']
    headers.extend([f.label for f in custom_fields])
    ws.append(headers)
    
    # 数据
    for student in not_submitted:
        row = [
            student.class_.name if student.class_ else '',
            student.student_id,
            student.name,
            student.email
        ]
        # 添加自定义字段值
        for f in custom_fields:
            row.append(student.get_custom_field(f.name, ''))
        ws.append(row)
    
    # 保存到内存
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'未交名单_{task.title}.xlsx'
    )
