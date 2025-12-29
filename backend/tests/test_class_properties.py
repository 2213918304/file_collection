"""
Property-based tests for class management module.

**Feature: file-collection-assistant, Property 16: 班级 CRUD 正确性**
**Validates: Requirements 7.3**

对于任意班级数据，创建后应能读取到；更新后应反映新数据；删除后应不存在。
"""
import pytest
from hypothesis import given, strategies as st, settings
from flask_jwt_extended import create_access_token
from app import db
from app.models import Class, User

# 生成班级名称的策略
class_name_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_- '),
    min_size=2, max_size=50
).filter(lambda x: x and x.strip())

# 生成描述的策略
description_strategy = st.text(max_size=200)


class TestClassProperties:
    """班级 CRUD 属性测试"""
    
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
    
    @settings(max_examples=100)
    @given(
        name=class_name_strategy,
        description=description_strategy
    )
    def test_class_crud_roundtrip(self, app, client, name, description):
        """
        Property 16: 班级 CRUD 正确性
        
        对于任意班级数据：
        - 创建后应能读取到相同数据
        - 更新后应反映新数据
        - 删除后应不存在
        """
        with app.app_context():
            token = self.get_admin_token(app)
            headers = {'Authorization': f'Bearer {token}'}
            
            # 清理可能存在的同名班级
            existing = Class.query.filter_by(name=name.strip()).first()
            if existing:
                db.session.delete(existing)
                db.session.commit()
            
            # 1. 创建班级
            response = client.post('/api/classes', 
                json={'name': name.strip(), 'description': description},
                headers=headers
            )
            assert response.status_code == 201, f"创建应成功: {response.get_json()}"
            created = response.get_json()
            class_id = created['id']
            
            # 2. 读取班级 - 验证数据一致
            response = client.get(f'/api/classes/{class_id}')
            assert response.status_code == 200
            read_data = response.get_json()
            assert read_data['name'] == name.strip(), "读取的名称应与创建时一致"
            assert read_data['description'] == description, "读取的描述应与创建时一致"
            
            # 3. 更新班级
            new_name = name.strip() + '_updated'
            new_description = description + '_updated'
            response = client.put(f'/api/classes/{class_id}',
                json={'name': new_name, 'description': new_description},
                headers=headers
            )
            assert response.status_code == 200, f"更新应成功: {response.get_json()}"
            
            # 4. 验证更新后的数据
            response = client.get(f'/api/classes/{class_id}')
            assert response.status_code == 200
            updated_data = response.get_json()
            assert updated_data['name'] == new_name, "更新后名称应改变"
            assert updated_data['description'] == new_description, "更新后描述应改变"
            
            # 5. 删除班级
            response = client.delete(f'/api/classes/{class_id}', headers=headers)
            assert response.status_code == 200, "删除应成功"
            
            # 6. 验证删除后不存在
            response = client.get(f'/api/classes/{class_id}')
            assert response.status_code == 404, "删除后应返回 404"
    
    @settings(max_examples=50)
    @given(name=class_name_strategy)
    def test_duplicate_class_name_rejected(self, app, client, name):
        """
        测试重复班级名称被拒绝
        """
        with app.app_context():
            token = self.get_admin_token(app)
            headers = {'Authorization': f'Bearer {token}'}
            
            # 清理可能存在的同名班级
            existing = Class.query.filter_by(name=name.strip()).first()
            if existing:
                db.session.delete(existing)
                db.session.commit()
            
            # 创建第一个班级
            response = client.post('/api/classes',
                json={'name': name.strip()},
                headers=headers
            )
            assert response.status_code == 201
            class_id = response.get_json()['id']
            
            # 尝试创建同名班级
            response = client.post('/api/classes',
                json={'name': name.strip()},
                headers=headers
            )
            assert response.status_code == 400, "重复名称应被拒绝"
            
            # 清理
            client.delete(f'/api/classes/{class_id}', headers=headers)
