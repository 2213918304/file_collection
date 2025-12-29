from app.models.user import User
from app.models.class_model import Class
from app.models.task import Task, task_classes
from app.models.submission import Submission
from app.models.email_template import EmailTemplate
from app.models.email_log import EmailLog
from app.models.setting import Setting
from app.models.custom_field import CustomField
from app.models.naming_template import NamingTemplate, PackageStructure

__all__ = ['User', 'Class', 'Task', 'task_classes', 'Submission', 'EmailTemplate', 'EmailLog', 'Setting', 'CustomField', 'NamingTemplate', 'PackageStructure']
