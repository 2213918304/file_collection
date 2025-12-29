"""
Property-based tests for task management module.

**Feature: file-collection-assistant, Property 2: 任务数据往返一致性**
**Feature: file-collection-assistant, Property 14: 任务列表排序正确性**
**Validates: Requirements 2.1, 2.3, 2.4, 2.6**
"""
import pytest
from hypothesis import given, strategies as st, settings
from flask_jwt_extended import create_access_token
from app import db
from app.models import Task, Class, User
from datetime import datetime, timedelta

# 生成任务标题的策略
title_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_- '),
    min_size=2, max_size=100
).filter(lambda x: x and x.strip())

# 生成描述的策略
description_strategy = st.text(max_size=500)

# 生成命名规则的策略
naming_rule_strategy = st.sampled_from([
    '{class}_{student_id}_{name}',
    '{student_id}_{name}_{task}',
    '{class}_{name}_{date}',
    '{student_id}_{task}_{date}',
    '{major}_{student_id}_{name}'  # 使用自定义字段
])

# 生成文件格式的策略
formats_strategy = st.lists(
    st.sampled_from(['.pdf', '.docx', '.doc', '.zip', '.rar', '.txt']),
    min_size=0, max_size=5, unique=True
)


class TestTaskProperties:
    """任务属性测试"""
    
    def get_admin_token(self, app):
        """获取管理员 token"""
        with app.app_context():
            admin = User.query.filter_by(role='admin').first()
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
            return create_access_token(identity=admin.id)
    
    def create_test_class(self, app):
        """创建测试班级"""
        with app.app_context():
            cls = Class.query.first()
            if not cls:
                cls = Class(name='测试班级')
                db.session.add(cls)
                db.session.commit()
            return cls.id
    
    @settings(max_examples=100)
    @given(
        title=title_strategy,
        description=description_strategy,
        naming_rule=naming_rule_strategy,
        allowed_formats=formats_strategy
    )
    def test_task_data_roundtrip(self, app, client, title, description, naming_rule, allowed_formats):
        """
        Property 2: 任务数据往返一致性
        
        对于任意有效的任务数据，创建任务后再读取，应得到等价的任务数据。
        """
        with app.app_context():
            token = self.get_admin_token(app)
            headers = {'Authorization': f'Bearer {token}'}
            class_id = self.create_test_class(app)
            
            # 创建任务
            deadline = (datetime.utcnow() + timedelta(days=7)).isoformat()
            response = client.post('/api/tasks',
                json={
                    'title': title.strip(),
                    'description': description,
                    'deadline': deadline,
                    'class_ids': [class_id],
                    'naming_rule': naming_rule,
                    'allowed_formats': allowed_formats
                },
                headers=headers
            )
            assert response.status_code == 201, f"创建应成功: {response.get_json()}"
            created = response.get_json()
            task_id = created['id']
            
            # 读取任务
            response = client.get(f'/api/tasks/{task_id}', headers=headers)
            assert response.status_code == 200
            read_data = response.get_json()
            
            # 验证数据一致性
            assert read_data['title'] == title.strip(), "标题应一致"
            assert read_data['description'] == description, "描述应一致"
            assert read_data['naming_rule'] == naming_rule, "命名规则应一致"
            assert set(read_data['allowed_formats']) == set(allowed_formats), "允许格式应一致"
            
            # 清理
            client.delete(f'/api/tasks/{task_id}', headers=headers)
    
    @settings(max_examples=50)
    @given(
        titles=st.lists(title_strategy, min_size=3, max_size=10)
    )
    def test_task_list_sorted_by_deadline(self, app, client, titles):
        """
        Property 14: 任务列表排序正确性
        
        对于任意任务列表，返回结果应按截止时间升序排列。
        """
        with app.app_context():
            token = self.get_admin_token(app)
            headers = {'Authorization': f'Bearer {token}'}
            class_id = self.create_test_class(app)
            
            # 清理现有任务
            Task.query.delete()
            db.session.commit()
            
            # 创建多个任务，使用不同的截止时间
            task_ids = []
            base_time = datetime.utcnow()
            
            for i, title in enumerate(titles):
                # 随机分配截止时间
                days_offset = (i * 3) % 30 + 1  # 1-30天
                deadline = (base_time + timedelta(days=days_offset)).isoformat()
                
                response = client.post('/api/tasks',
                    json={
                        'title': f'{title.strip()}_{i}',
                        'deadline': deadline,
                        'class_ids': [class_id]
                    },
                    headers=headers
                )
                if response.status_code == 201:
                    task_ids.append(response.get_json()['id'])
            
            # 获取任务列表
            response = client.get('/api/tasks', headers=headers)
            assert response.status_code == 200
            tasks = response.get_json()
            
            # 验证按截止时间排序
            deadlines = [t['deadline'] for t in tasks]
            assert deadlines == sorted(deadlines), "任务应按截止时间升序排列"
            
            # 清理
            for task_id in task_ids:
                client.delete(f'/api/tasks/{task_id}', headers=headers)
    
    @settings(max_examples=50)
    @given(
        title=title_strategy,
        new_title=title_strategy,
        new_description=description_strategy
    )
    def test_task_update_reflects_changes(self, app, client, title, new_title, new_description):
        """
        测试任务更新后数据正确反映
        """
        with app.app_context():
            token = self.get_admin_token(app)
            headers = {'Authorization': f'Bearer {token}'}
            class_id = self.create_test_class(app)
            
            # 创建任务
            deadline = (datetime.utcnow() + timedelta(days=7)).isoformat()
            response = client.post('/api/tasks',
                json={
                    'title': title.strip(),
                    'deadline': deadline,
                    'class_ids': [class_id]
                },
                headers=headers
            )
            assert response.status_code == 201
            task_id = response.get_json()['id']
            
            # 更新任务
            response = client.put(f'/api/tasks/{task_id}',
                json={
                    'title': new_title.strip(),
                    'description': new_description
                },
                headers=headers
            )
            assert response.status_code == 200
            
            # 验证更新
            response = client.get(f'/api/tasks/{task_id}', headers=headers)
            assert response.status_code == 200
            updated = response.get_json()
            assert updated['title'] == new_title.strip(), "标题应更新"
            assert updated['description'] == new_description, "描述应更新"
            
            # 清理
            client.delete(f'/api/tasks/{task_id}', headers=headers)
