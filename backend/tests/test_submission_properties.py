"""
Property-based tests for file submission module.

**Feature: file-collection-assistant, Property 4: 文件格式验证正确性**
**Feature: file-collection-assistant, Property 5: 文件大小验证正确性**
**Feature: file-collection-assistant, Property 6: 重复提交覆盖正确性**
**Feature: file-collection-assistant, Property 7: 迟交标记正确性**
**Validates: Requirements 3.2, 3.3, 3.4, 3.6**
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from flask_jwt_extended import create_access_token
from app import db
from app.models import Task, Class, User, Submission
from datetime import datetime, timedelta
import io
import os

# 生成文件扩展名的策略
allowed_ext_strategy = st.sampled_from(['.pdf', '.docx', '.doc'])
disallowed_ext_strategy = st.sampled_from(['.exe', '.bat', '.sh', '.py', '.js'])


class TestSubmissionProperties:
    """文件提交属性测试"""
    
    def setup_test_data(self, app, deadline_offset_days=7):
        """设置测试数据"""
        with app.app_context():
            # 创建班级
            cls = Class.query.filter_by(name='测试班级').first()
            if not cls:
                cls = Class(name='测试班级')
                db.session.add(cls)
                db.session.commit()
            
            # 创建学生
            student = User.query.filter_by(username='test_student').first()
            if not student:
                student = User(
                    username='test_student',
                    email='student@test.com',
                    role='student',
                    student_id='20230001',
                    name='测试学生',
                    class_id=cls.id
                )
                student.set_password('password123')
                db.session.add(student)
                db.session.commit()
            
            # 创建管理员
            admin = User.query.filter_by(username='test_admin').first()
            if not admin:
                admin = User(
                    username='test_admin',
                    email='admin@test.com',
                    role='admin',
                    name='测试管理员'
                )
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
            
            # 创建任务
            deadline = datetime.utcnow() + timedelta(days=deadline_offset_days)
            task = Task(
                title='测试任务',
                deadline=deadline,
                allowed_formats=['.pdf', '.docx', '.doc'],
                max_file_size=1024 * 1024,  # 1MB
                created_by=admin.id
            )
            task.classes = [cls]
            db.session.add(task)
            db.session.commit()
            
            return {
                'class_id': cls.id,
                'student_id': student.id,
                'admin_id': admin.id,
                'task_id': task.id,
                'student_token': create_access_token(identity=student.id),
                'admin_token': create_access_token(identity=admin.id)
            }
    
    @settings(max_examples=50)
    @given(ext=allowed_ext_strategy)
    def test_allowed_file_format_accepted(self, app, client, ext):
        """
        Property 4: 文件格式验证正确性 - 允许的格式应被接受
        """
        with app.app_context():
            data = self.setup_test_data(app)
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            # 创建测试文件
            file_content = b'test content'
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(file_content), f'test{ext}')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 201, f"允许的格式 {ext} 应被接受: {response.get_json()}"
            
            # 清理
            Submission.query.filter_by(task_id=data['task_id']).delete()
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    @settings(max_examples=50)
    @given(ext=disallowed_ext_strategy)
    def test_disallowed_file_format_rejected(self, app, client, ext):
        """
        Property 4: 文件格式验证正确性 - 不允许的格式应被拒绝
        """
        with app.app_context():
            data = self.setup_test_data(app)
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            # 创建测试文件
            file_content = b'test content'
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(file_content), f'test{ext}')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 415, f"不允许的格式 {ext} 应被拒绝"
            
            # 清理
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    @settings(max_examples=20)
    @given(file_size_kb=st.integers(min_value=1025, max_value=2048))
    def test_oversized_file_rejected(self, app, client, file_size_kb):
        """
        Property 5: 文件大小验证正确性 - 超过限制的文件应被拒绝
        """
        with app.app_context():
            data = self.setup_test_data(app)
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            # 创建超大文件 (任务限制为 1MB)
            file_content = b'x' * (file_size_kb * 1024)
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(file_content), 'test.pdf')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 413, f"超大文件应被拒绝: {response.get_json()}"
            
            # 清理
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    @settings(max_examples=20)
    @given(file_size_kb=st.integers(min_value=1, max_value=500))
    def test_valid_size_file_accepted(self, app, client, file_size_kb):
        """
        Property 5: 文件大小验证正确性 - 不超过限制的文件应被接受
        """
        with app.app_context():
            data = self.setup_test_data(app)
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            # 创建合适大小的文件
            file_content = b'x' * (file_size_kb * 1024)
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(file_content), 'test.pdf')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 201, f"合适大小的文件应被接受: {response.get_json()}"
            
            # 清理
            Submission.query.filter_by(task_id=data['task_id']).delete()
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    def test_duplicate_submission_overwrites(self, app, client):
        """
        Property 6: 重复提交覆盖正确性
        
        对于同一学生和任务，如果提交多次，系统中应只保留最新的提交记录。
        """
        with app.app_context():
            data = self.setup_test_data(app)
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            # 第一次提交
            file_data1 = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(b'first content'), 'first.pdf')
            }
            response1 = client.post('/api/submissions',
                data=file_data1,
                headers=headers,
                content_type='multipart/form-data'
            )
            assert response1.status_code == 201
            first_submission = response1.get_json()
            
            # 第二次提交
            file_data2 = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(b'second content'), 'second.pdf')
            }
            response2 = client.post('/api/submissions',
                data=file_data2,
                headers=headers,
                content_type='multipart/form-data'
            )
            assert response2.status_code == 201
            second_submission = response2.get_json()
            
            # 验证只有一条记录
            submissions = Submission.query.filter_by(
                task_id=data['task_id'],
                user_id=data['student_id']
            ).all()
            assert len(submissions) == 1, "应该只有一条提交记录"
            
            # 验证是最新的提交
            assert submissions[0].original_filename == 'second.pdf', "应该是最新的文件"
            
            # 清理
            Submission.query.filter_by(task_id=data['task_id']).delete()
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    def test_late_submission_marked(self, app, client):
        """
        Property 7: 迟交标记正确性
        
        如果提交时间晚于任务截止时间，则 is_late 应为 True。
        """
        with app.app_context():
            # 创建已过期的任务
            data = self.setup_test_data(app, deadline_offset_days=-1)  # 截止时间在昨天
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(b'late content'), 'late.pdf')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 201, "迟交应该被允许"
            submission = response.get_json()
            assert submission['is_late'] == True, "迟交应该被标记"
            
            # 清理
            Submission.query.filter_by(task_id=data['task_id']).delete()
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
    
    def test_on_time_submission_not_marked_late(self, app, client):
        """
        Property 7: 迟交标记正确性
        
        如果提交时间早于任务截止时间，则 is_late 应为 False。
        """
        with app.app_context():
            data = self.setup_test_data(app, deadline_offset_days=7)  # 截止时间在7天后
            headers = {'Authorization': f'Bearer {data["student_token"]}'}
            
            file_data = {
                'task_id': str(data['task_id']),
                'file': (io.BytesIO(b'on time content'), 'ontime.pdf')
            }
            
            response = client.post('/api/submissions',
                data=file_data,
                headers=headers,
                content_type='multipart/form-data'
            )
            
            assert response.status_code == 201
            submission = response.get_json()
            assert submission['is_late'] == False, "按时提交不应被标记为迟交"
            
            # 清理
            Submission.query.filter_by(task_id=data['task_id']).delete()
            Task.query.filter_by(id=data['task_id']).delete()
            db.session.commit()
