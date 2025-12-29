-- 创建数据库
CREATE DATABASE IF NOT EXISTS file_collection DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE file_collection;

-- 班级表
CREATE TABLE IF NOT EXISTS classes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(100) NOT NULL,
    role VARCHAR(20) DEFAULT 'student',
    student_id VARCHAR(50),
    name VARCHAR(100),
    class_id INT,
    custom_fields JSON,  -- 自定义字段值，如 {"major": "计算机", "school": "信息学院"}
    password_changed BOOLEAN DEFAULT TRUE,  -- 是否已修改默认密码
    allow_quick_login BOOLEAN DEFAULT TRUE,  -- 是否允许快捷登录
    can_manage BOOLEAN DEFAULT FALSE,  -- 是否有管理权限（发布任务、管理作业）
    email_verified BOOLEAN DEFAULT FALSE,  -- 邮箱是否已验证
    profile_completed BOOLEAN DEFAULT FALSE,  -- 个人信息是否完善
    reset_token VARCHAR(100),  -- 密码重置令牌
    reset_token_expires DATETIME,  -- 令牌过期时间
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL,
    INDEX idx_class_id (class_id),
    INDEX idx_role (role),
    INDEX idx_student_id (student_id),
    INDEX idx_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 自定义字段定义表
CREATE TABLE IF NOT EXISTS custom_fields (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL,  -- 字段名（英文，用于命名规则如 {major}）
    label VARCHAR(100) NOT NULL,        -- 显示名称（中文）
    field_type VARCHAR(20) DEFAULT 'text',  -- text, select, number
    options JSON,                       -- select 类型的选项列表
    required BOOLEAN DEFAULT FALSE,
    placeholder VARCHAR(200),
    sort_order INT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 任务表
CREATE TABLE IF NOT EXISTS tasks (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    deadline DATETIME NOT NULL,
    naming_rule VARCHAR(200) DEFAULT '{class}_{student_id}_{name}',
    allowed_formats JSON,
    max_file_size INT DEFAULT 10485760,
    max_total_size INT DEFAULT 104857600,  -- 总大小限制，默认100MB
    file_mode VARCHAR(20) DEFAULT 'single',  -- 'single' | 'multi'
    file_slots JSON,  -- 多文件模式槽位配置 [{"name": "报告", "naming_rule": "报告", "allowed_formats": [".pdf"], "required": true}]
    enable_naming BOOLEAN DEFAULT TRUE,  -- 是否启用命名规则
    created_by INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_deadline (deadline),
    INDEX idx_created_by (created_by)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 任务-班级关联表
CREATE TABLE IF NOT EXISTS task_classes (
    task_id INT,
    class_id INT,
    PRIMARY KEY (task_id, class_id),
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 提交记录表
CREATE TABLE IF NOT EXISTS submissions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    task_id INT NOT NULL,
    user_id INT NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    renamed_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size INT,
    slot_name VARCHAR(100),  -- 多文件模式时的槽位名称
    status VARCHAR(20) DEFAULT 'normal',  -- 状态：normal/rejected
    is_late BOOLEAN DEFAULT FALSE,
    submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_task_user (task_id, user_id),
    INDEX idx_task_id (task_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 邮件模板表
CREATE TABLE IF NOT EXISTS email_templates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    subject VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    scene VARCHAR(50) DEFAULT 'custom',  -- 场景类型：submit_success/reminder/deadline_change/rejection/custom
    is_default BOOLEAN DEFAULT FALSE,  -- 是否为默认模板
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 邮件发送记录表
CREATE TABLE IF NOT EXISTS email_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    task_id INT,
    recipient_id INT,
    recipient_email VARCHAR(100),
    subject VARCHAR(200),
    status VARCHAR(20),
    error_message TEXT,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE SET NULL,
    FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_task_id (task_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 系统配置表
CREATE TABLE IF NOT EXISTS settings (
    `key` VARCHAR(50) PRIMARY KEY,
    value TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 命名模板表
CREATE TABLE IF NOT EXISTS naming_templates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    template_type VARCHAR(20) DEFAULT 'file',  -- 'file' | 'folder'
    rule VARCHAR(500) NOT NULL,
    is_system BOOLEAN DEFAULT FALSE,
    created_by INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_type (template_type),
    INDEX idx_system (is_system)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 打包结构模板表
CREATE TABLE IF NOT EXISTS package_structures (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description VARCHAR(500),
    structure JSON NOT NULL,  -- 树状结构定义
    is_system BOOLEAN DEFAULT FALSE,
    created_by INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_system (is_system)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 插入默认管理员账号 (密码: admin123)
INSERT INTO users (username, password_hash, email, role, name) 
VALUES ('admin', 'scrypt:32768:8:1$salt$hash', 'admin@example.com', 'admin', '管理员')
ON DUPLICATE KEY UPDATE username=username;

-- 插入默认配置
INSERT INTO settings (`key`, value) VALUES 
('default_naming_rule', '{class}_{student_id}_{name}'),
('max_file_size', '10485760')
ON DUPLICATE KEY UPDATE `key`=`key`;


-- ============ 数据库迁移命令（用于已有数据库） ============
-- 如果数据库已存在，运行以下命令添加新字段：

-- 添加 can_manage 字段到 users 表
-- ALTER TABLE users ADD COLUMN can_manage BOOLEAN DEFAULT FALSE AFTER allow_quick_login;

-- 添加 status 字段到 submissions 表
-- ALTER TABLE submissions ADD COLUMN status VARCHAR(20) DEFAULT 'normal' AFTER slot_name;

-- 添加 scene 和 is_default 字段到 email_templates 表
-- ALTER TABLE email_templates ADD COLUMN scene VARCHAR(50) DEFAULT 'custom' AFTER body;
-- ALTER TABLE email_templates ADD COLUMN is_default BOOLEAN DEFAULT FALSE AFTER scene;

-- 添加命名模板表（新功能）
-- CREATE TABLE IF NOT EXISTS naming_templates (
--     id INT PRIMARY KEY AUTO_INCREMENT,
--     name VARCHAR(100) NOT NULL,
--     description VARCHAR(500),
--     template_type VARCHAR(20) DEFAULT 'file',
--     rule VARCHAR(500) NOT NULL,
--     is_system BOOLEAN DEFAULT FALSE,
--     created_by INT,
--     created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
--     FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
--     INDEX idx_type (template_type),
--     INDEX idx_system (is_system)
-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 添加打包结构表（新功能）
-- CREATE TABLE IF NOT EXISTS package_structures (
--     id INT PRIMARY KEY AUTO_INCREMENT,
--     name VARCHAR(100) NOT NULL,
--     description VARCHAR(500),
--     structure JSON NOT NULL,
--     is_system BOOLEAN DEFAULT FALSE,
--     created_by INT,
--     created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
--     FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
--     INDEX idx_system (is_system)
-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
