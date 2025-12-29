"""
邮件服务

支持的模板变量:
- {student_name}: 学生姓名
- {student_id}: 学号
- {task_name}: 任务名称
- {deadline}: 截止时间
- {class_name}: 班级名称
- {submit_time}: 提交时间
- {file_count}: 文件数量
- {file_list}: 文件列表
- {task_url}: 任务提交链接
- {site_url}: 网站地址
- {reason}: 打回理由
"""
import smtplib
import re
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from flask import current_app
from app import db
from app.models import EmailLog, Setting, EmailTemplate


def get_smtp_config() -> Dict[str, str]:
    """获取 SMTP 配置"""
    return {
        'host': Setting.get('smtp_host', ''),
        'port': int(Setting.get('smtp_port', '465')),
        'user': Setting.get('smtp_user', ''),
        'password': Setting.get('smtp_password', '')
    }


def get_site_url() -> str:
    """获取网站地址"""
    return Setting.get('site_url', 'http://localhost:3000')


def is_email_enabled() -> bool:
    """检查邮件功能是否启用"""
    return Setting.get('email_enabled', 'true').lower() == 'true'


def is_submit_notification_enabled() -> bool:
    """检查提交成功通知是否启用"""
    return Setting.get('email_submit_notification', 'true').lower() == 'true'


def is_reminder_enabled() -> bool:
    """检查提醒邮件是否启用"""
    return Setting.get('email_reminder_enabled', 'true').lower() == 'true'


def apply_template_variables(template: str, context: Dict[str, str]) -> str:
    """应用模板变量替换"""
    result = template
    for key, value in context.items():
        result = result.replace(f'{{{key}}}', str(value) if value else '')
    # 移除未替换的变量
    result = re.sub(r'\{[^}]+\}', '', result)
    return result


def send_email(
    to_email: str,
    subject: str,
    body: str,
    task_id: Optional[int] = None,
    recipient_id: Optional[int] = None
) -> Tuple[bool, str]:
    """发送邮件"""
    config = get_smtp_config()
    
    if not config['host'] or not config['user']:
        error_msg = 'SMTP 配置不完整'
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg
    
    try:
        is_html = '<html' in body.lower() or '<!doctype html' in body.lower()
        
        msg = MIMEMultipart()
        msg['From'] = config['user']
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html' if is_html else 'plain', 'utf-8'))
        
        port = config['port']
        if port == 465:
            # SSL 连接
            import ssl
            context = ssl.create_default_context()
            server = smtplib.SMTP_SSL(config['host'], port, timeout=30, context=context)
            try:
                server.login(config['user'], config['password'])
                server.send_message(msg)
            finally:
                try:
                    server.quit()
                except:
                    pass
        else:
            # STARTTLS 连接
            server = smtplib.SMTP(config['host'], port, timeout=30)
            try:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(config['user'], config['password'])
                server.send_message(msg)
            finally:
                try:
                    server.quit()
                except:
                    pass
        
        log_email(task_id, recipient_id, to_email, subject, 'sent')
        return True, ''
        
    except smtplib.SMTPAuthenticationError as e:
        error_msg = f'SMTP 认证失败，请检查用户名和授权码: {e}'
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg
    except smtplib.SMTPConnectError as e:
        error_msg = f'无法连接到 SMTP 服务器: {e}'
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg
    except smtplib.SMTPServerDisconnected as e:
        error_msg = f'SMTP 服务器断开连接，请检查授权码是否有效: {e}'
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg
    except TimeoutError as e:
        error_msg = f'连接超时，请检查网络或 SMTP 服务器地址: {e}'
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg
    except Exception as e:
        error_msg = str(e)
        log_email(task_id, recipient_id, to_email, subject, 'failed', error_msg)
        return False, error_msg


def send_single_email(to_email: str, subject: str, body: str) -> Tuple[bool, str]:
    """发送单封邮件（简化版，用于测试发送）"""
    config = get_smtp_config()
    
    if not config['host'] or not config['user']:
        return False, 'SMTP 配置不完整'
    
    try:
        is_html = '<html' in body.lower() or '<!doctype html' in body.lower()
        
        msg = MIMEMultipart()
        msg['From'] = config['user']
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html' if is_html else 'plain', 'utf-8'))
        
        port = config['port']
        if port == 465:
            import ssl
            context = ssl.create_default_context()
            server = smtplib.SMTP_SSL(config['host'], port, timeout=30, context=context)
            try:
                server.login(config['user'], config['password'])
                server.send_message(msg)
            finally:
                try:
                    server.quit()
                except:
                    pass
        else:
            server = smtplib.SMTP(config['host'], port, timeout=30)
            try:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(config['user'], config['password'])
                server.send_message(msg)
            finally:
                try:
                    server.quit()
                except:
                    pass
        
        return True, ''
    except smtplib.SMTPAuthenticationError as e:
        error_msg = f'SMTP 认证失败，请检查授权码是否正确'
        print(f"邮件发送失败: {error_msg} - {e}")
        return False, error_msg
    except smtplib.SMTPServerDisconnected as e:
        error_msg = f'SMTP 服务器断开连接，请检查：1.授权码是否有效 2.是否开启了SMTP服务'
        print(f"邮件发送失败: {error_msg} - {e}")
        return False, error_msg
    except TimeoutError as e:
        error_msg = f'连接超时，请检查网络'
        print(f"邮件发送失败: {error_msg} - {e}")
        return False, error_msg
    except Exception as e:
        error_msg = str(e)
        print(f"邮件发送失败: {error_msg}")
        return False, error_msg


def log_email(task_id, recipient_id, recipient_email, subject, status, error_message=None):
    """记录邮件发送日志"""
    try:
        log = EmailLog(
            task_id=task_id,
            recipient_id=recipient_id,
            recipient_email=recipient_email,
            subject=subject,
            status=status,
            error_message=error_message
        )
        db.session.add(log)
        db.session.commit()
    except:
        db.session.rollback()


# ============ 默认邮件模板 ============

def get_default_submit_success_template() -> Tuple[str, str]:
    """获取默认提交成功模板"""
    subject = '【提交成功】{task_name} 已收到您的作业'
    body = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f7fa; margin: 0; padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width: 600px; margin: 0 auto;">
<tr>
<td style="background: linear-gradient(135deg, #00B42A 0%, #23C343 100%); padding: 32px; text-align: center; border-radius: 12px 12px 0 0;">
<div style="font-size: 48px; margin-bottom: 12px;">✅</div>
<h1 style="color: #fff; margin: 0; font-size: 24px; font-weight: 500;">提交成功</h1>
</td>
</tr>
<tr>
<td style="background: #fff; padding: 32px;">
<p style="font-size: 16px; color: #1D2129; margin: 0 0 20px 0;">亲爱的 {student_name} 同学：</p>
<p style="font-size: 14px; color: #4E5969; margin: 0 0 20px 0;">恭喜！您的作业已成功提交。</p>
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="background: #E8FFEA; border-radius: 8px; border: 1px solid #AFF0B5;">
<tr><td style="padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%">
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px; width: 80px;">任务名称</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{task_name}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">提交时间</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{submit_time}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">文件数量</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{file_count} 个文件</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">截止时间</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{deadline}</td>
</tr>
</table>
</td></tr>
</table>
<p style="font-size: 14px; color: #4E5969; margin: 20px 0;">如需修改，请在截止时间前重新提交即可覆盖原文件。</p>
<p style="margin: 20px 0 0 0;">
<a href="{task_url}" style="display: inline-block; background: #165DFF; color: #fff; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-size: 14px;">查看提交详情</a>
</p>
</td>
</tr>
<tr>
<td style="background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; border-radius: 0 0 12px 12px;">
文件收集系统 © 2026 By LuoZe<br>
此邮件由系统自动发送，请勿直接回复
</td>
</tr>
</table>
</body>
</html>'''
    return subject, body


def get_default_reminder_template() -> Tuple[str, str]:
    """获取默认提醒模板"""
    subject = '【作业提醒】{task_name} 即将截止'
    body = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f7fa; margin: 0; padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width: 600px; margin: 0 auto;">
<tr>
<td style="background: linear-gradient(135deg, #165DFF 0%, #0FC6C2 100%); padding: 32px; text-align: center; border-radius: 12px 12px 0 0;">
<h1 style="color: #fff; margin: 0; font-size: 24px; font-weight: 500;">📚 作业提交提醒</h1>
<p style="color: rgba(255,255,255,0.9); margin: 8px 0 0; font-size: 14px;">文件收集系统</p>
</td>
</tr>
<tr>
<td style="background: #fff; padding: 32px;">
<p style="font-size: 16px; color: #1D2129; margin: 0 0 20px 0;">亲爱的 {student_name} 同学：</p>
<p style="font-size: 14px; color: #4E5969; margin: 0 0 20px 0;">您有一项作业即将截止，请及时提交！</p>
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="background: #F7F8FA; border-radius: 8px;">
<tr><td style="padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%">
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px; width: 80px;">任务名称</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{task_name}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">截止时间</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{deadline}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">提交状态</td>
<td style="padding: 6px 0; color: #F53F3F; font-size: 14px; font-weight: 500;">未提交</td>
</tr>
</table>
</td></tr>
</table>
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="background: #FFF7E8; border-left: 4px solid #FF7D00; border-radius: 4px; margin: 20px 0;">
<tr><td style="padding: 16px;">
<strong style="color: #FF7D00;">⏰ 温馨提示：</strong>
<span style="color: #4E5969;">请在截止时间前完成提交，逾期可能无法补交。</span>
</td></tr>
</table>
<p style="margin: 20px 0 0 0;">
<a href="{task_url}" style="display: inline-block; background: #165DFF; color: #fff; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-size: 14px;">立即提交作业</a>
</p>
</td>
</tr>
<tr>
<td style="background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; border-radius: 0 0 12px 12px;">
文件收集系统 © 2026 By LuoZe<br>
此邮件由系统自动发送，请勿直接回复
</td>
</tr>
</table>
</body>
</html>'''
    return subject, body


def get_default_deadline_change_template() -> Tuple[str, str]:
    """获取默认截止时间变更模板"""
    subject = '【通知】{task_name} 截止时间已变更'
    body = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f7fa; margin: 0; padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width: 600px; margin: 0 auto;">
<tr>
<td style="background: linear-gradient(135deg, #722ED1 0%, #F759AB 100%); padding: 32px; text-align: center; border-radius: 12px 12px 0 0;">
<h1 style="color: #fff; margin: 0; font-size: 24px; font-weight: 500;">📅 截止时间变更通知</h1>
</td>
</tr>
<tr>
<td style="background: #fff; padding: 32px;">
<p style="font-size: 16px; color: #1D2129; margin: 0 0 20px 0;">亲爱的 {student_name} 同学：</p>
<p style="font-size: 14px; color: #4E5969; margin: 0 0 20px 0;">任务 <strong>{task_name}</strong> 的截止时间已变更，请注意新的截止时间：</p>
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="background: #F5E8FF; border-radius: 8px; text-align: center;">
<tr><td style="padding: 24px;">
<div style="color: #86909C; font-size: 12px; margin-bottom: 8px;">新截止时间</div>
<div style="color: #722ED1; font-size: 24px; font-weight: 600;">{deadline}</div>
</td></tr>
</table>
<p style="font-size: 14px; color: #4E5969; margin: 20px 0;">请合理安排时间，按时完成提交。</p>
<p style="margin: 20px 0 0 0;">
<a href="{task_url}" style="display: inline-block; background: #165DFF; color: #fff; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-size: 14px;">查看任务详情</a>
</p>
</td>
</tr>
<tr>
<td style="background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; border-radius: 0 0 12px 12px;">
文件收集系统 © 2026 By LuoZe<br>
此邮件由系统自动发送，请勿直接回复
</td>
</tr>
</table>
</body>
</html>'''
    return subject, body


def get_default_rejection_template() -> Tuple[str, str]:
    """获取默认打回通知模板"""
    subject = '【作业打回】{task_name} 需要重新提交'
    body = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #f5f7fa; margin: 0; padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width: 600px; margin: 0 auto;">
<tr>
<td style="background: linear-gradient(135deg, #F53F3F 0%, #FF7D00 100%); padding: 32px; text-align: center; border-radius: 12px 12px 0 0;">
<div style="font-size: 48px; margin-bottom: 12px;">⚠️</div>
<h1 style="color: #fff; margin: 0; font-size: 24px; font-weight: 500;">作业已被打回</h1>
</td>
</tr>
<tr>
<td style="background: #fff; padding: 32px;">
<p style="font-size: 16px; color: #1D2129; margin: 0 0 20px 0;">亲爱的 {student_name} 同学：</p>
<p style="font-size: 14px; color: #4E5969; margin: 0 0 20px 0;">您提交的作业已被打回，请检查后重新提交。</p>
<table cellpadding="0" cellspacing="0" border="0" width="100%" style="background: #FFF7E8; border-radius: 8px; border: 1px solid #FFCF8B;">
<tr><td style="padding: 20px;">
<table cellpadding="0" cellspacing="0" border="0" width="100%">
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px; width: 80px;">任务名称</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{task_name}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">文件名</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{file_name}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">打回理由</td>
<td style="padding: 6px 0; color: #F53F3F; font-size: 14px; font-weight: 500;">{reason}</td>
</tr>
<tr>
<td style="padding: 6px 0; color: #86909C; font-size: 14px;">截止时间</td>
<td style="padding: 6px 0; color: #1D2129; font-size: 14px; font-weight: 500;">{deadline}</td>
</tr>
</table>
</td></tr>
</table>
<p style="font-size: 14px; color: #4E5969; margin: 20px 0;">请在截止时间前重新提交正确的文件。</p>
<p style="margin: 20px 0 0 0;">
<a href="{task_url}" style="display: inline-block; background: #165DFF; color: #fff; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-size: 14px;">重新提交</a>
</p>
</td>
</tr>
<tr>
<td style="background: #F7F8FA; padding: 20px; text-align: center; color: #86909C; font-size: 12px; border-radius: 0 0 12px 12px;">
文件收集系统 © 2026 By LuoZe<br>
此邮件由系统自动发送，请勿直接回复
</td>
</tr>
</table>
</body>
</html>'''
    return subject, body


# ============ 发送邮件功能 ============

def send_submission_notification(user, task, file_count: int = 1):
    """
    发送提交成功通知邮件（异步，多文件只发一封）
    
    Args:
        user: 用户对象
        task: 任务对象
        file_count: 提交的文件数量
    """
    if not is_email_enabled() or not is_submit_notification_enabled():
        return
    
    if not user.email:
        return
    
    # 在主线程中准备所有需要的数据（包括数据库访问）
    user_email = user.email
    user_name = user.name or user.username
    user_student_id = user.student_id or ''
    user_id = user.id
    class_name = user.class_.name if user.class_ else ''
    task_id = task.id
    task_title = task.title
    task_deadline = task.deadline.strftime('%Y-%m-%d %H:%M') if task.deadline else ''
    
    # 在主线程中获取 SMTP 配置
    smtp_config = get_smtp_config()
    
    # 获取提交成功模板（在主线程中）
    template = EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_SUBMIT_SUCCESS)
    
    if template:
        subject_tpl = template.subject
        body_tpl = template.body
    else:
        subject_tpl, body_tpl = get_default_submit_success_template()
    
    site_url = get_site_url()
    task_url = f"{site_url}/student/task/{task_id}"
    
    from app.models.submission import get_china_now
    submit_time = get_china_now()
    
    context = {
        'student_name': user_name,
        'student_id': user_student_id,
        'task_name': task_title,
        'deadline': task_deadline,
        'class_name': class_name,
        'submit_time': submit_time.strftime('%Y-%m-%d %H:%M:%S'),
        'file_count': str(file_count),
        'task_url': task_url,
        'site_url': site_url
    }
    
    subject = apply_template_variables(subject_tpl, context)
    body = apply_template_variables(body_tpl, context)
    
    # 异步发送邮件（使用已获取的配置，不访问数据库）
    def send_async():
        try:
            if not smtp_config['host'] or not smtp_config['user']:
                print("SMTP 配置不完整，无法发送邮件")
                return
            
            is_html = '<html' in body.lower() or '<!doctype html' in body.lower()
            
            msg = MIMEMultipart()
            msg['From'] = smtp_config['user']
            msg['To'] = user_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'html' if is_html else 'plain', 'utf-8'))
            
            port = smtp_config['port']
            if port == 465:
                server = smtplib.SMTP_SSL(smtp_config['host'], port)
                try:
                    server.login(smtp_config['user'], smtp_config['password'])
                    server.send_message(msg)
                    print(f"提交通知邮件发送成功: {user_email}")
                finally:
                    try:
                        server.quit()
                    except:
                        pass
            else:
                server = smtplib.SMTP(smtp_config['host'], port)
                try:
                    server.starttls()
                    server.login(smtp_config['user'], smtp_config['password'])
                    server.send_message(msg)
                    print(f"提交通知邮件发送成功: {user_email}")
                finally:
                    try:
                        server.quit()
                    except:
                        pass
        except Exception as e:
            print(f"发送提交通知邮件失败: {e}")
    
    thread = threading.Thread(target=send_async)
    thread.start()


def send_reminder_emails(task, students: List, template_subject: str, template_body: str) -> Dict:
    """批量发送提醒邮件"""
    sent = 0
    failed = 0
    details = []
    
    site_url = get_site_url()
    task_url = f"{site_url}/student/task/{task.id}"
    
    for student in students:
        if not student.email:
            continue
            
        context = {
            'student_name': student.name or student.username,
            'student_id': student.student_id or '',
            'task_name': task.title,
            'deadline': task.deadline.strftime('%Y-%m-%d %H:%M') if task.deadline else '',
            'class_name': student.class_.name if student.class_ else '',
            'task_url': task_url,
            'site_url': site_url
        }
        
        subject = apply_template_variables(template_subject, context)
        body = apply_template_variables(template_body, context)
        
        success, error = send_email(
            student.email,
            subject,
            body,
            task_id=task.id,
            recipient_id=student.id
        )
        
        if success:
            sent += 1
            details.append({'email': student.email, 'status': 'sent'})
        else:
            failed += 1
            details.append({'email': student.email, 'status': 'failed', 'error': error})
    
    return {'sent': sent, 'failed': failed, 'details': details}


def send_batch_reminder(task_id: int, target: str = 'not_submitted', template_id: int = None) -> Dict:
    """批量发送提醒邮件"""
    if not is_email_enabled():
        return {'sent': 0, 'failed': 0, 'message': '邮件功能已禁用'}
    
    from app.models import Task, User, Submission
    
    task = Task.query.get(task_id)
    if not task:
        return {'sent': 0, 'failed': 0, 'message': '任务不存在'}
    
    # 获取目标班级的所有学生
    class_ids = [c.id for c in task.classes]
    all_students = User.query.filter(
        User.class_id.in_(class_ids),
        User.role == 'student'
    ).all()
    
    # 获取已提交的学生 ID
    submitted_ids = {s.user_id for s in Submission.query.filter_by(task_id=task_id).all()}
    
    # 根据目标筛选学生
    if target == 'not_submitted':
        students = [s for s in all_students if s.id not in submitted_ids and s.email]
    elif target == 'submitted':
        students = [s for s in all_students if s.id in submitted_ids and s.email]
    else:
        students = [s for s in all_students if s.email]
    
    if not students:
        return {'sent': 0, 'failed': 0, 'message': '没有符合条件的学生'}
    
    # 获取模板
    if template_id:
        template = EmailTemplate.query.get(template_id)
        if template:
            subject_tpl = template.subject
            body_tpl = template.body
        else:
            subject_tpl, body_tpl = get_default_reminder_template()
    else:
        # 使用默认提醒模板
        template = EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_REMINDER)
        if template:
            subject_tpl = template.subject
            body_tpl = template.body
        else:
            subject_tpl, body_tpl = get_default_reminder_template()
    
    return send_reminder_emails(task, students, subject_tpl, body_tpl)


def send_deadline_change_notification(task, students: List):
    """发送截止时间变更通知"""
    if not is_email_enabled():
        return {'sent': 0, 'failed': 0, 'message': '邮件功能已禁用'}
    
    # 获取截止时间变更模板
    template = EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_DEADLINE_CHANGE)
    
    if template:
        subject_tpl = template.subject
        body_tpl = template.body
    else:
        subject_tpl, body_tpl = get_default_deadline_change_template()
    
    return send_reminder_emails(task, students, subject_tpl, body_tpl)


def send_rejection_notification(user, task, submission, reason=''):
    """发送作业打回通知邮件（异步）"""
    print(f"[打回邮件] 开始处理，用户: {user.email}, 任务: {task.title}")
    
    if not is_email_enabled():
        print("[打回邮件] 邮件功能未启用")
        return
    
    if not user.email:
        print("[打回邮件] 用户没有邮箱")
        return
    
    # 在主线程中准备所有数据
    user_email = user.email
    user_name = user.name or user.username
    task_id = task.id
    task_title = task.title
    task_deadline = task.deadline.strftime('%Y-%m-%d %H:%M') if task.deadline else ''
    file_name = submission.renamed_filename
    reject_reason = reason or '未说明'
    
    # 获取 SMTP 配置
    smtp_config = get_smtp_config()
    print(f"[打回邮件] SMTP配置: host={smtp_config['host']}, port={smtp_config['port']}, user={smtp_config['user']}")
    
    if not smtp_config['host'] or not smtp_config['user']:
        print("[打回邮件] SMTP配置不完整")
        return
    
    # 获取打回通知模板
    template = EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_REJECTION)
    if template:
        subject_tpl = template.subject
        body_tpl = template.body
        print(f"[打回邮件] 使用自定义模板: {template.name}")
    else:
        subject_tpl, body_tpl = get_default_rejection_template()
        print("[打回邮件] 使用默认模板")
    
    site_url = get_site_url()
    task_url = f"{site_url}/student/task/{task_id}"
    
    context = {
        'student_name': user_name,
        'task_name': task_title,
        'deadline': task_deadline,
        'file_name': file_name,
        'reason': reject_reason,
        'task_url': task_url,
        'site_url': site_url
    }
    
    subject = apply_template_variables(subject_tpl, context)
    body = apply_template_variables(body_tpl, context)
    
    # 异步发送
    def send_async():
        try:
            is_html = '<html' in body.lower() or '<!doctype html' in body.lower()
            msg = MIMEMultipart()
            msg['From'] = smtp_config['user']
            msg['To'] = user_email
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'html' if is_html else 'plain', 'utf-8'))
            
            port = smtp_config['port']
            if port == 465:
                server = smtplib.SMTP_SSL(smtp_config['host'], port)
                try:
                    server.login(smtp_config['user'], smtp_config['password'])
                    server.send_message(msg)
                    print(f"打回通知邮件发送成功: {user_email}")
                finally:
                    try:
                        server.quit()
                    except:
                        pass
            else:
                server = smtplib.SMTP(smtp_config['host'], port)
                try:
                    server.starttls()
                    server.login(smtp_config['user'], smtp_config['password'])
                    server.send_message(msg)
                    print(f"打回通知邮件发送成功: {user_email}")
                finally:
                    try:
                        server.quit()
                    except:
                        pass
        except Exception as e:
            print(f"发送打回通知邮件失败: {e}")
    
    thread = threading.Thread(target=send_async)
    thread.start()


def init_default_templates():
    """初始化默认邮件模板（如果不存在）"""
    # 提交成功模板
    if not EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_SUBMIT_SUCCESS):
        subject, body = get_default_submit_success_template()
        template = EmailTemplate(
            name='提交成功通知（默认）',
            subject=subject,
            body=body,
            scene=EmailTemplate.SCENE_SUBMIT_SUCCESS,
            is_default=True
        )
        db.session.add(template)
    
    # 提醒模板
    if not EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_REMINDER):
        subject, body = get_default_reminder_template()
        template = EmailTemplate(
            name='作业提交提醒（默认）',
            subject=subject,
            body=body,
            scene=EmailTemplate.SCENE_REMINDER,
            is_default=True
        )
        db.session.add(template)
    
    # 截止时间变更模板
    if not EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_DEADLINE_CHANGE):
        subject, body = get_default_deadline_change_template()
        template = EmailTemplate(
            name='截止时间变更通知（默认）',
            subject=subject,
            body=body,
            scene=EmailTemplate.SCENE_DEADLINE_CHANGE,
            is_default=True
        )
        db.session.add(template)
    
    # 打回通知模板
    if not EmailTemplate.get_default_for_scene(EmailTemplate.SCENE_REJECTION):
        subject, body = get_default_rejection_template()
        template = EmailTemplate(
            name='作业打回通知（默认）',
            subject=subject,
            body=body,
            scene=EmailTemplate.SCENE_REJECTION,
            is_default=True
        )
        db.session.add(template)
    
    try:
        db.session.commit()
    except:
        db.session.rollback()
