# 测试说明（毕设附录可用）

## 如何运行

在项目根目录、已激活虚拟环境并安装 `requirements.txt` 后：

```bash
python manage.py test
```

仅运行安全相关用例：

```bash
python manage.py test accounts.tests.DashboardPermissionTests courses.tests.CourseSecurityTests
```

## 覆盖率（可选）

需先安装 [coverage](https://coverage.readthedocs.io/)：

```bash
pip install coverage
coverage run --source='accounts,courses,config' manage.py test
coverage report
```

`coverage report` 会显示各模块行覆盖率。论文中可写：**核心路径以 `accounts.tests`、`courses.tests` 中测试类为主，辅以覆盖率工具对 `accounts`/`courses`/`config` 做抽样统计**；不必追求 100% 行覆盖，重点覆盖**权限、选课、学习进度、作业/考试、批改**。

## 核心测试用例与 PRD/答辩对应

| 编号 | 场景 | 测试类/用例 | 说明 |
|------|------|-------------|------|
| S1 | 学生/教师 Dashboard 角色隔离 | `DashboardPermissionTests` | 非对应角色 302 回首页 |
| S2 | 未选课禁止提交作业/考试 | `CourseSecurityTests::test_*_requires_enrollment` | 重定向到课程页且无记录 |
| S3 | 选课后可提交、可重交 | `test_assignment_submit_succeeds_after_enrollment` 等 | 同一条目 update_or_create |
| S4 | 截止/时间窗 | `test_assignment_submit_blocked_after_due_date` 等 | |
| S5 | 教师仅能操作自己的课程 | `test_other_teacher_cannot_delete_assignment` 等 | `get_object_or_404(..., course__teacher=...)` 返回 404 |
| S6 | 危险操作仅 POST | `test_teacher_delete_endpoints_require_post` 等 | 删除类返回 405 |
| S7 | 注册/登录 | `SignupTests`, `LoginTests` | 角色入口校验 |
| S8 | API 鉴权 | `APITests::test_api_teacher_permission` | 学生无法 POST 建课 |
| S9 | 核心 REST | `APITests` 若干 | 列表、选课、证书等 JSON |

## 浏览器 E2E（Playwright）

`e2e/` 目录为 **真实 Chromium** 下的端到端用例（与 `manage.py test` 的 Django `Client` 不同，会启动 Live Server 并操作页面元素）。

**安装与首次拉取浏览器**（建议先 `python3 -m venv venv` 与 `source venv/bin/activate`）：

```bash
python3 -m pip install -r requirements-e2e.txt
python3 -m playwright install chromium
```

**运行**（用模块方式，避免 `pytest` 未进 `PATH`）：

```bash
python3 -m pytest
```

根目录的 `pytest.ini` 将 `testpaths` 指到 `e2e/`，故默认**只**跑 E2E。  
`python manage.py test` 已由 `config.test_runner.AppOnlyDiscoverRunner` 限制为**仅** `accounts` 与 `courses` 应用（避免无参时误扫到根目录 `e2e/` 并因缺少 Playwright 失败）。

| 用例文件 | 覆盖场景 |
|----------|----------|
| `e2e/test_public.py` | 首页、未登录访课程重定向、Admin 登录页 |
| `e2e/test_auth.py` | 学生/教师注册、学生登录-登出-再登录 |
| `e2e/test_course_flow.py` | 浏览课表与详情、选课、交作业、标记课时完成 |
| `e2e/test_teacher_flow.py` | 教师登录、教师课程列表进入管理页 |
| `e2e/test_student_pages.py` | 我的课程、学习日历、通知、成就、账户设置、学习记录、推荐课 |
| `e2e/test_exam_flow.py` | 时间窗内提交考试 |
| `e2e/test_teacher_grading.py` | 教师进入批改页、打分并回到提交列表 |
| `e2e/test_rbac_e2e.py` | 教师/学生越权互访专页、提示文案 |
| `e2e/test_interaction.py` | 收藏/取消收藏、课程问答、学习计划 |
| `e2e/test_inbox_and_teacher.py` | 站内信、教师创建课程表单、课程数据分析页 |

#### pip 报 `SSL: CERTIFICATE_VERIFY_FAILED` 时

**优先（macOS 使用 python.org 安装包时）**：打开「应用程序」里 **Python 3.12** 文件夹，运行 **`Install Certificates.command`**，重开终端后再执行上面的 `python3 -m pip install ...`。

**仍失败时**（常见于公司代理解密 HTTPS、或根证书未导入本机），可临时在**当前终端**使用（仅作开发权宜，长期应让 IT 配好证书/代理）：

```bash
python3 -m pip install -r requirements-e2e.txt \
  --trusted-host pypi.org --trusted-host files.pythonhosted.org --trusted-host pypi.python.org
```

`playwright install` 若仍因 SSL 失败，请配置好系统代理或 `HTTP_PROXY`/`HTTPS_PROXY` 后再试。

CI 或离线环境需能访问 PyPI 与 Playwright 的浏览器下载源。

#### E2E 报 `SynchronousOnlyOperation: You cannot call this from an async context`

由 `pytest-playwright` 与 `live_server`/`transactional_db` 组合引起。仓库内 `e2e/conftest.py` 已设置 `DJANGO_ALLOW_ASYNC_UNSAFE=1`（仅测试用）。若你自行拆 conftest，请保留该环境变量或参考 [Django 异步说明](https://docs.djangoproject.com/en/stable/topics/async/)。


