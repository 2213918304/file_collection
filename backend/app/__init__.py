from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from config import Config
import os

db = SQLAlchemy()
jwt = JWTManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # JWT error handlers
    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        return jsonify({'error': {'code': 'INVALID_TOKEN', 'message': '无效的令牌'}}), 401
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'error': {'code': 'TOKEN_EXPIRED', 'message': '令牌已过期，请重新登录'}}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error_string):
        return jsonify({'error': {'code': 'MISSING_TOKEN', 'message': '缺少认证令牌'}}), 401
    # Ensure upload folder exists - use absolute path
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    upload_folder = os.path.join(base_dir, app.config.get('UPLOAD_FOLDER', 'uploads'))
    app.config['UPLOAD_FOLDER'] = upload_folder
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.tasks import tasks_bp
    from app.routes.submissions import submissions_bp
    from app.routes.classes import classes_bp
    from app.routes.students import students_bp
    from app.routes.notifications import notifications_bp
    from app.routes.settings import settings_bp
    from app.routes.custom_fields import custom_fields_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.naming_templates import bp as naming_templates_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    app.register_blueprint(submissions_bp, url_prefix='/api/submissions')
    app.register_blueprint(classes_bp, url_prefix='/api/classes')
    app.register_blueprint(students_bp, url_prefix='/api/students')
    app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
    app.register_blueprint(settings_bp, url_prefix='/api/settings')
    app.register_blueprint(custom_fields_bp, url_prefix='/api/custom-fields')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(naming_templates_bp)
    
    # 初始化默认邮件模板和命名模板
    with app.app_context():
        try:
            from app.services.email_service import init_default_templates
            init_default_templates()
        except Exception as e:
            print(f"初始化默认邮件模板失败: {e}")
        
        try:
            from app.services.naming_template_service import init_default_naming_templates
            init_default_naming_templates()
        except Exception as e:
            print(f"初始化默认命名模板失败: {e}")
    
    return app
