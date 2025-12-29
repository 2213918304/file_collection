import pytest
from app import create_app, db
from app.models import User, Class
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    JWT_SECRET_KEY = 'test-jwt-secret'

@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def sample_class(app):
    with app.app_context():
        cls = Class(name='测试班级', description='测试用班级')
        db.session.add(cls)
        db.session.commit()
        return cls.id

@pytest.fixture
def sample_user(app, sample_class):
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            role='student',
            student_id='20230001',
            name='测试用户',
            class_id=sample_class
        )
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        return user.id

@pytest.fixture
def admin_user(app):
    with app.app_context():
        user = User(
            username='admin',
            email='admin@example.com',
            role='admin',
            name='管理员'
        )
        user.set_password('admin123')
        db.session.add(user)
        db.session.commit()
        return user.id
