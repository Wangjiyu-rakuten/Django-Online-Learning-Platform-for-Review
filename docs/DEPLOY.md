# 部署与答辩环境快速说明

## 一、一键 Docker（推荐答辩演示）

1. 确保已安装 [Docker](https://docs.docker.com/get-docker/) 与 Docker Compose。

2. 在仓库根目录**先设置密钥与域名**（勿使用示例密钥上线）：

```bash
export SECRET_KEY="答辩前请用随机字符串替换"
export ALLOWED_HOSTS="127.0.0.1,localhost,0.0.0.0"
```

3. 启动（首次会构建镜像）：

```bash
docker compose up --build
```

4. 浏览器访问：http://127.0.0.1:8000/  
   若本机有防火墙/端口占用，可改 `docker-compose.yml` 中 `ports` 映射。

5. 创建管理员（在正在运行的 `web` 容器内，或服务启动后新开端口执行 `docker compose exec web python manage.py createsuperuser`）以便演示 Django Admin 后台数据。

> `docker-compose.yml` 中已传 `DEBUG=False`、Celery 与 Redis；请同时传入 **`SECRET_KEY` 与 `ALLOWED_HOSTS`**，否则 `DEBUG=False` 时可能出现 `DisallowedHost` 或安全问题。见根目录 **`.env.example`**。

## 二、环境变量与生产清单

- `SECRET_KEY`：必填，随机长字符串。  
- `DEBUG`：生产为 `False`。  
- `ALLOWED_HOSTS`：实际域名与服务器 IP。  
- 日志：生产下应用日志以控制台为主，见 `config/settings.py` 中 `LOGGING`。

## 三、使用 PostgreSQL（可选）

本仓库默认 **SQLite**（`config/settings.py` 中 `DATABASES`），适合开发与毕设说明。

若需接近真实部署，可：

1. 安装 `psycopg[binary]`（或你偏好的 MySQL 驱动），  
2. 在 `config/settings.py` 中按 Django 文档将 `DATABASES['default']` 改为 `ENGINE='django.db.backends.postgresql'` 及 `NAME`/`USER`/`PASSWORD`/`HOST`/`PORT`，  
3. 通过环境变量注入口令，**不要**把密码写进仓库。

论文中可写一小段：**开发用 SQLite 便捷；生产推荐 PostgreSQL，原因（事务、并发、备份）**。

## 四、Django Admin

1. `python manage.py createsuperuser`  
2. 访问 `/admin/`  
3. 主要模型已注册在 `accounts/admin.py`、`courses/admin.py`，可快速查课程、选课、作业提交等。

## 五、静态与媒体

- `collectstatic`：Docker 入口命令已含；裸机 Gunicorn 前请执行 `python manage.py collectstatic`。  
- `MEDIA`：大文件请配置 Web 服务器直传或对象存储，毕设中可单列为「可改进点」。
