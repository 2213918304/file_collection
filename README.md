# 文件收集助手

基于 Python Flask + Vue3 + ArcoDesign + MySQL 的作业收集管理系统。

## 功能特性

- 📝 **任务管理**: 创建作业任务，设置截止时间、文件格式限制
- 📤 **文件上传**: 学生上传作业，自动按规则重命名
- 📊 **统计分析**: 按班级查看提交情况，导出未交名单
- 📧 **邮件提醒**: 向未交学生发送提醒邮件
- 🔧 **自定义字段**: 管理员可添加专业、学校等自定义字段用于命名

## 快速开始

### 1. 数据库配置

```sql
-- 创建数据库
CREATE DATABASE file_collection DEFAULT CHARACTER SET utf8mb4;
```

或运行初始化脚本：
```bash
mysql -u root -p < backend/init_db.sql
```

### 2. 后端启动

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
```

后端运行在 http://localhost:5000

### 3. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 http://localhost:3000

## 默认账号

首次运行后，需要手动创建管理员账号：

```python
# 在 Python shell 中执行
from app import create_app, db
from app.models import User

app = create_app()
with app.app_context():
    admin = User(
        username='admin',
        email='admin@example.com',
        role='admin',
        name='管理员'
    )
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
```

## 命名规则变量

| 变量 | 说明 |
|------|------|
| `{class}` | 班级名称 |
| `{student_id}` | 学号 |
| `{name}` | 学生姓名 |
| `{task}` | 任务标题 |
| `{date}` | 提交日期 |
| `{ext}` | 文件扩展名 |
| `{自定义字段名}` | 如 `{major}`, `{school}` |

示例: `{class}_{student_id}_{name}` → `计算机2301_20230001_张三.pdf`

## 项目结构

```
├── backend/                 # Flask 后端
│   ├── app/
│   │   ├── models/         # 数据模型
│   │   ├── routes/         # API 路由
│   │   ├── services/       # 业务服务
│   │   └── utils/          # 工具函数
│   ├── tests/              # 测试文件
│   └── requirements.txt
├── frontend/               # Vue3 前端
│   ├── src/
│   │   ├── api/           # API 调用
│   │   ├── views/         # 页面组件
│   │   ├── stores/        # 状态管理
│   │   └── router/        # 路由配置
│   └── package.json
└── README.md
```

## 技术栈

- **后端**: Python 3.10+, Flask, SQLAlchemy, JWT
- **前端**: Vue 3, TypeScript, ArcoDesign, Pinia
- **数据库**: MySQL 8.0+
- **测试**: pytest, Hypothesis (属性测试)
