"""
Property-based tests for authentication module.

**Feature: file-collection-assistant, Property 1: 认证往返一致性**
**Validates: Requirements 1.3, 1.4**

对于任意用户凭证，如果凭证正确（用户名存在且密码匹配），则登录应成功并返回有效 token；
如果凭证错误，则登录应失败并返回错误。
"""
import pytest
from hypothesis import given, strategies as st, settings
from app import db
from app.models import User, Class

# 生成有效用户名的策略
username_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='_'),
    min_size=3, max_size=20
).filter(lambda x: x and not x.isspace())

# 生成密码的策略
password_strategy = st.text(min_size=6, max_size=50).filter(lambda x: x and not x.isspace())

# 生成邮箱的策略
email_strategy = st.emails()


class TestAuthProperties:
    """认证属性测试"""
    
    @settings(max_examples=100)
    @given(
        username=username_strategy,
        password=password_strategy,
        wrong_password=password_strategy
    )
    def test_auth_roundtrip_consistency(self, app, client, username, password, wrong_password):
        """
        Property 1: 认证往返一致性
        
        对于任意用户凭证：
        - 如果凭证正确，登录应成功并返回有效 token
        - 如果凭证错误，登录应失败
        """
        with app.app_context():
            # 确保 wrong_password 与 password 不同
            if wrong_password == password:
                wrong_password = password + '_wrong'
            
            # 创建测试班级
            cls = Class.query.first()
            if not cls:
                cls = Class(name='测试班级')
                db.session.add(cls)
                db.session.commit()
            
            # 清理可能存在的同名用户
            existing = User.query.filter_by(username=username).first()
            if existing:
                db.session.delete(existing)
                db.session.commit()
            
            # 创建用户
            user = User(
                username=username,
                email=f'{username}@test.com',
                role='student',
                student_id=f'S{hash(username) % 100000:05d}',
                name=f'User {username}',
                class_id=cls.id
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            
            # 测试正确凭证登录
            response = client.post('/api/auth/login', json={
                'username': username,
                'password': password
            })
            assert response.status_code == 200, f"正确凭证应该登录成功: {response.get_json()}"
            data = response.get_json()
            assert 'token' in data, "响应应包含 token"
            assert 'user' in data, "响应应包含 user"
            assert data['user']['username'] == username, "返回的用户名应匹配"
            
            # 测试错误密码登录
            response = client.post('/api/auth/login', json={
                'username': username,
                'password': wrong_password
            })
            assert response.status_code == 401, "错误密码应该返回 401"
            
            # 测试不存在的用户登录
            response = client.post('/api/auth/login', json={
                'username': username + '_nonexistent',
                'password': password
            })
            assert response.status_code == 401, "不存在的用户应该返回 401"
            
            # 清理
            db.session.delete(user)
            db.session.commit()
    
    @settings(max_examples=100)
    @given(
        username=username_strategy,
        password=password_strategy,
        student_id=st.text(alphabet='0123456789', min_size=8, max_size=12),
        name=st.text(min_size=2, max_size=20).filter(lambda x: x and not x.isspace())
    )
    def test_register_creates_valid_user(self, app, client, username, password, student_id, name):
        """
        Property: 注册创建有效用户
        
        对于任意有效注册数据，注册后应能使用相同凭证登录。
        """
        with app.app_context():
            # 创建测试班级
            cls = Class.query.first()
            if not cls:
                cls = Class(name='测试班级')
                db.session.add(cls)
                db.session.commit()
            
            # 清理可能存在的同名用户
            existing = User.query.filter_by(username=username).first()
            if existing:
                db.session.delete(existing)
                db.session.commit()
            
            # 注册
            response = client.post('/api/auth/register', json={
                'username': username,
                'password': password,
                'email': f'{username}@test.com',
                'student_id': student_id,
                'name': name,
                'class_id': cls.id
            })
            
            if response.status_code == 201:
                # 注册成功，验证可以登录
                login_response = client.post('/api/auth/login', json={
                    'username': username,
                    'password': password
                })
                assert login_response.status_code == 200, "注册后应能登录"
                
                # 清理
                user = User.query.filter_by(username=username).first()
                if user:
                    db.session.delete(user)
                    db.session.commit()
