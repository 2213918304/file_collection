# 宝塔部署指南

## 一、准备工作

### 1. 上传文件
将以下文件夹上传到服务器（如 `/www/wwwroot/file-collection/`）：
- `backend/` - 后端代码
- `frontend/dist/` - 前端构建产物

### 2. 安装依赖
在宝塔面板安装：
- Python 3.9+
- MySQL 5.7+
- Nginx

---

## 二、数据库配置

### 1. 创建数据库
在宝塔 MySQL 管理中创建数据库：
- 数据库名：`file_collection`
- 字符集：`utf8mb4`

### 2. 导入数据库
```bash
mysql -u root -p file_collection < /www/wwwroot/file-collection/backend/init_db.sql
```

---

## 三、后端部署

### 1. 创建 Python 虚拟环境
```bash
cd /www/wwwroot/file-collection/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

### 2. 配置环境变量
编辑 `.env` 文件，修改数据库配置：
```bash
cp .env.production .env
nano .env
```

修改以下配置：
```
DB_HOST=localhost
DB_PORT=3306
DB_USER=你的数据库用户名
DB_PASSWORD=你的数据库密码
DB_NAME=file_collection
SECRET_KEY=随机生成的密钥
JWT_SECRET_KEY=随机生成的JWT密钥
```

### 3. 创建日志目录
```bash
mkdir -p logs uploads
chmod 755 logs uploads
```

### 4. 初始化数据库表
```bash
source venv/bin/activate
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all(); print('OK')"
```

### 5. 创建管理员账号
```bash
python create_admin.py
```

### 6. 测试运行
```bash
gunicorn -c gunicorn.conf.py wsgi:app
```

---

## 四、宝塔 Python 项目配置

### 方式一：使用宝塔 Python 项目管理器

1. 打开宝塔面板 → 网站 → Python项目
2. 添加项目：
   - 项目路径：`/www/wwwroot/file-collection/backend`
   - 启动文件：`wsgi.py`
   - 端口：`5000`
   - Python版本：3.9+

### 方式二：使用 Supervisor（推荐）

1. 安装 Supervisor：
```bash
pip install supervisor
```

2. 创建配置文件 `/etc/supervisor/conf.d/file_collection.conf`：
```ini
[program:file_collection]
directory=/www/wwwroot/file-collection/backend
command=/www/wwwroot/file-collection/backend/venv/bin/gunicorn -c gunicorn.conf.py wsgi:app
user=www
autostart=true
autorestart=true
stderr_logfile=/www/wwwroot/file-collection/backend/logs/supervisor_err.log
stdout_logfile=/www/wwwroot/file-collection/backend/logs/supervisor_out.log
```

3. 启动服务：
```bash
supervisorctl reread
supervisorctl update
supervisorctl start file_collection
```

---

## 五、Nginx 配置

在宝塔面板创建网站，然后修改 Nginx 配置：

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 修改为你的域名
    
    # 前端静态文件
    root /www/wwwroot/file-collection/frontend/dist;
    index index.html;
    
    # 前端路由
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # API 代理到后端
    location /api {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 文件上传大小限制
        client_max_body_size 100M;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # 上传文件访问（如果需要直接访问）
    location /uploads {
        alias /www/wwwroot/file-collection/backend/uploads;
    }
    
    # 日志
    access_log /www/wwwlogs/file-collection.access.log;
    error_log /www/wwwlogs/file-collection.error.log;
}
```

---

## 六、HTTPS 配置（推荐）

1. 在宝塔面板申请 SSL 证书
2. 开启强制 HTTPS
3. 修改系统设置中的 `site_url` 为 `https://your-domain.com`

---

## 七、常用命令

```bash
# 进入项目目录
cd /www/wwwroot/file-collection/backend

# 激活虚拟环境
source venv/bin/activate

# 查看日志
tail -f logs/error.log

# 重启服务（Supervisor）
supervisorctl restart file_collection

# 重启服务（宝塔Python项目）
# 在宝塔面板操作
```

---

## 八、注意事项

1. **安全**：生产环境务必修改 `SECRET_KEY` 和 `JWT_SECRET_KEY`
2. **备份**：定期备份数据库和 uploads 文件夹
3. **权限**：确保 uploads 目录有写入权限
4. **防火墙**：确保 80/443 端口开放
5. **邮件**：在系统设置中配置 SMTP 服务器

---

## 九、默认账号

- 用户名：`admin`
- 密码：`admin123`

**首次登录后请立即修改密码！**
