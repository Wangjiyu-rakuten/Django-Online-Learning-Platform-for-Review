# 在线学习平台 - Django 毕业设计项目

基于 Django 5.2 构建的全功能在线学习平台，支持教师创建课程与管理教学，学生选课、学习、提交作业和参加考试。涵盖课程公告、学习笔记、问答系统、站内私信、成就勋章、数据分析等丰富功能。

## 毕设范围说明（与 PRD/答辩口径）

- **本仓库已实现**：以 README 中「学生端 / 教师端 / 技术栈 / 安全机制」与业务代码、测试为准的完整学习平台功能；含 Django Admin（`accounts/admin.py`、`courses/admin.py`）便于演示数据查询。  
- **可列为扩展/后续工作**（非必须项）：如 PRD 中曾讨论的选课审核、支付闭环、更细的章节化运营等，若未在界面与需求文档中落字，建议答辩时明确为**展望**，避免与 README 功能列表被评委交叉追问时产生歧义。  
- 详细测试用例与覆盖率写法见 **`docs/TESTING.md`**；一键 Docker 与生产环境注意项见 **`docs/DEPLOY.md`**。环境变量样例见 **`.env.example`**（不要提交含真实密钥的 `.env`）。

## 项目特点

- **角色分离**：学生和教师双角色体系，独立的登录入口和功能模块
- **课程管理**：教师可创建课程（含封面图片）、上传视频课件、发布作业和考试
- **学习追踪**：学生可追踪学习进度，查看学习记录和成绩
- **自动证书**：完成课程所有课时后自动颁发结业证书
- **课程公告**：教师发布课程公告，自动通知所有已选课学生
- **学习笔记**：学生可对每个课时记录笔记，支持私密和公开模式
- **学习计划**：学生可制定周学习目标并追踪完成进度
- **课程问答**：结构化师生问答，支持提问、回答、采纳最佳回答
- **站内私信**：师生之间私信沟通，未读消息实时提醒
- **成就系统**：10 种学习成就勋章，完成里程碑自动授予
- **排行榜**：课程排行榜展示学生综合表现
- **学习日历**：一站式查看作业截止、考试安排和课程活动
- **数据分析**：教师可查看 30 天学生学习趋势、选课趋势和逐一进度
- **课程评价**：五星评分与文字评价，支持修改评价
- **讨论区**：支持回复/嵌套评论的课程讨论区
- **通知系统**：作业/考试/公告/证书等全方位自动通知
- **搜索筛选**：关键词搜索、分类筛选、多维度排序
- **响应式设计**：统一 CSS 变量暗色主题，适配移动端

## 技术栈

| 层次 | 技术 |
|------|------|
| 后端框架 | Django 5.2 (Python 3.10+) |
| 数据库 | SQLite（开发） |
| 前端 | HTML5 + CSS3（CSS Variables, Flexbox, Grid） + 原生 JS |
| 数据可视化 | Chart.js 4 |
| 图片处理 | Pillow |
| 包管理 | pip + requirements.txt |

## 系统架构

```
config/             Django 项目配置
accounts/           用户认证模块（模型、视图、表单、工具函数）
courses/            课程业务模块（模型、视图、表单、管理命令）
templates/          Jinja2 模板（base.html + 30+ 子页面）
static/css/         全局样式表
static/js/          全局脚本
media/              用户上传文件（视频、课件、头像、封面等）
```

## 数据模型（23 个）

### 用户模块 (accounts)
- **UserProfile**：用户角色（学生/教师）、头像、个人简介
- **Notification**：站内通知（标题、内容、跳转链接、已读状态）

### 课程模块 (courses)
- **Course**：课程（标题、介绍、封面图、分类、标签、难度、价格）
- **Enrollment**：学生选课记录
- **Lesson**：课时（视频、课件、排序）
- **LessonProgress**：学生课时完成记录
- **Assignment / AssignmentSubmission**：作业发布与提交
- **Exam / ExamSubmission**：考试发布与提交
- **Discussion**：课程讨论（支持嵌套回复）
- **CourseReview**：课程评分与评价
- **CourseFavorite**：课程收藏
- **Certificate**：课程结业证书
- **Announcement**：课程公告（支持置顶）
- **LessonNote**：学习笔记（私密/公开）
- **StudyPlan**：学习计划（周目标追踪）
- **CourseQA / QAAnswer**：课程问答与回答（支持采纳最佳回答）
- **Message**：站内私信
- **Achievement / UserAchievement**：成就勋章定义与用户获得记录
- **CourseEvent**：课程日历事件

## 功能模块

### 学生端
| 功能 | 说明 |
|------|------|
| 学生仪表盘 | 统计概览、7天学习图表、最近课程、通知 |
| 课程浏览 | 搜索、分类筛选、排序、分页 |
| 课程详情 | 课时视频、作业考试、公告、问答、讨论、评价 |
| 我的课程 | 已选课程进度追踪、继续学习 |
| 学习笔记 | 课时笔记记录，支持私密/公开 |
| 学习计划 | 制定周目标，追踪实际完成情况 |
| 课程问答 | 提问、回答、采纳最佳回答 |
| 站内私信 | 收发私信、给教师/同学发消息 |
| 排行榜 | 课程排行榜，综合成绩与进度 |
| 成就勋章 | 10 种成就，自动达成授予 |
| 学习日历 | 作业截止、考试、活动时间线 |
| 课程证书 | 完成全部课时自动颁发 |
| 学习记录 | 历史记录查看与 CSV 导出 |
| 课程收藏 | 收藏感兴趣的课程 |

### 教师端
| 功能 | 说明 |
|------|------|
| 教师仪表盘 | 课程/学生统计、待批改、选课分布图表 |
| 课程管理 | CRUD 课程（含封面图片上传） |
| 课时管理 | 上传视频、课件 |
| 作业/考试管理 | 发布、编辑、批改、成绩导出 CSV |
| 课程公告 | 发布/编辑/删除公告，自动通知学生 |
| 数据分析 | 30天趋势图表、学生逐一进度、完课率 |
| 日历事件 | 创建课程活动事件 |
| 站内私信 | 给学生发送私信 |

## 安全机制

- Django CSRF 保护
- 角色权限装饰器（`@student_required` / `@teacher_required`），越权时提示**学生/教师**身份说明（见 `accounts/utils.py`、CBV 见 `courses/mixins.py`）
- 危险操作（删除课程资源、关投票、删大纲、删课时/作业/考试等）**仅接受 POST**（GET 返回 405，避免误触与 CSRF 滥用的组合风险）
- 课程归属权验证（`course__teacher=request.user` 等，教师仅管理自己课程下数据）
- 非 `DEBUG` 时 API 关闭 HTTP Basic 认证，仅保留 Session
- 前端删除确认对话框

## 环境变量（生产/答辩机）

- `SECRET_KEY`：必填，勿使用仓库内默认值。  
- `DEBUG`：生产为 `false`。  
- `ALLOWED_HOSTS`：逗号分隔域名与 IP。  

开发时可复制 `cp .env.example .env` 后按需编辑；`config/settings.py` 会读取上述变量（无 `.env` 文件时使用内置开发缺省，仅便于本地跑通）。

## 本地开发

```bash
# 1. 克隆项目
git clone <repo-url>
cd Django-online-learning-platform

# 2. 创建虚拟环境
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# （可选）环境变量
# cp .env.example .env

# 4. 数据库迁移
python manage.py migrate

# 5. 初始化成就数据
python manage.py seed_achievements

# 6. （可选）一键生成答辩演示数据
#    生成 2 个教师 / 10 个学生 / 5 门课，含课时、作业、考试、提交、评价、证书等
python manage.py seed_demo                 # 幂等执行
# python manage.py seed_demo --reset       # 先清空旧的演示账号再生成
# python manage.py seed_demo --password xxx  # 自定义统一密码（默认 demo1234）

# 7. 创建管理员（用于 /admin/ 后台）
python manage.py createsuperuser

# 8. 运行测试（可选，答辩前建议跑通）
# python manage.py test

# 9. 启动开发服务器
python manage.py runserver
```

访问 http://127.0.0.1:8000/ 即可查看平台首页；后台 http://127.0.0.1:8000/admin/ 。  
Docker 一键启动见 `docs/DEPLOY.md`。

### 演示账号（执行 `seed_demo` 后可用）

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 教师 | `teacher1` / `teacher2` | `demo1234` |
| 学生 | `student1` ... `student10` | `demo1234` |

> 答辩前推荐：先 `seed_achievements`，再 `seed_demo --reset`，登录 `teacher1` 演示教师工作台 / 批改 / 数据分析；登录 `student1`（已完成首门课全部课时，**已自动颁发证书**）演示学生闭环。

### 浏览器 E2E（Playwright）

```bash
pip install -r requirements-e2e.txt
playwright install chromium
pytest   # 根目录 pytest.ini 仅收集 e2e/ 目录
```

单元测试使用 `python manage.py test`（已配置为只跑 `accounts`、`courses` 内测试，与根目录 `e2e/` 互不影响）。详见 `docs/TESTING.md`。

## URL 路由总览

### 公共路由
| URL | 名称 | 说明 |
|-----|------|------|
| `/` | `home` | 平台首页 |
| `/courses/` | `course_list` | 课程列表 |
| `/courses/<id>/` | `course_detail` | 课程详情 |

### 学生功能
| URL | 名称 | 说明 |
|-----|------|------|
| `/accounts/student/login/` | `student_login` | 学生登录 |
| `/accounts/student/dashboard/` | `student_dashboard` | 学生仪表盘 |
| `/my-courses/` | `my_courses` | 我的课程 |
| `/my-certificates/` | `my_certificates` | 我的证书 |
| `/my-notes/` | `my_notes` | 我的笔记 |
| `/lessons/<id>/notes/` | `lesson_notes` | 课时笔记 |
| `/study-plans/` | `study_plans` | 学习计划 |
| `/courses/<id>/qa/` | `course_qa_list` | 课程问答列表 |
| `/qa/<id>/` | `course_qa_detail` | 问答详情 |
| `/inbox/` | `inbox` | 站内信箱 |
| `/calendar/` | `course_calendar` | 学习日历 |
| `/achievements/` | `achievements` | 成就勋章 |
| `/courses/<id>/leaderboard/` | `leaderboard` | 课程排行榜 |

### 教师功能
| URL | 名称 | 说明 |
|-----|------|------|
| `/accounts/teacher/login/` | `teacher_login` | 教师登录 |
| `/accounts/teacher/dashboard/` | `teacher_dashboard` | 教师仪表盘 |
| `/teacher/courses/` | `teacher_course_list` | 教师课程列表 |
| `/teacher/courses/create/` | `teacher_course_create` | 创建课程 |
| `/teacher/courses/<id>/` | `teacher_course_detail` | 课程管理详情 |
| `/teacher/courses/<id>/analytics/` | `teacher_analytics` | 课程数据分析 |
| `/teacher/courses/<id>/announcements/add/` | `teacher_announcement_create` | 发布公告 |
| `/teacher/courses/<id>/events/add/` | `teacher_event_create` | 添加日历事件 |

### 通用功能
| URL | 名称 | 说明 |
|-----|------|------|
| `/accounts/signup/` | `signup` | 注册 |
| `/accounts/logout/` | `logout` | 退出登录 |
| `/accounts/account/settings/` | `account_settings` | 账户设置 |
| `/accounts/notifications/` | `notifications` | 通知中心 |
| `/accounts/student/history/` | `learning_history` | 学习记录 |
