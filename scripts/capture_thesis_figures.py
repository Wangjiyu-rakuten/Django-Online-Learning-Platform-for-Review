#!/usr/bin/env python3
"""
毕业论文章节插图：一键截取 7 张界面 PNG（1920×1080）。

前置：
  pip install -r requirements-e2e.txt && playwright install chromium
  python manage.py migrate
  python manage.py seed_demo

用法：
  python scripts/capture_thesis_figures.py
  python scripts/capture_thesis_figures.py --base http://127.0.0.1:8000   # 已手动启动 runserver 时
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "1")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test.utils import setup_test_environment

from courses.models import Assignment, AssignmentSubmission, Course, Enrollment
from playwright.sync_api import sync_playwright

User = get_user_model()
FIGURES_DIR = ROOT / "Graduation-Thesis" / "figures"
VIEWPORT = {"width": 1920, "height": 1080}
DEMO_PASSWORD = "demo1234"


def _login_student(page, base: str, username: str = "student1") -> None:
    page.goto(f"{base}/accounts/student/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(DEMO_PASSWORD)
    page.get_by_role("button", name="登录学生账号").click()
    page.wait_for_load_state("networkidle")


def _login_teacher(page, base: str, username: str = "teacher1") -> None:
    page.goto(f"{base}/accounts/teacher/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(DEMO_PASSWORD)
    page.get_by_role("button", name="登录教师账号").click()
    page.wait_for_load_state("networkidle")


def _shot(page, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(800)
    page.screenshot(path=str(path), full_page=False)
    print(f"  ✓ {path.name}")


def _demo_context() -> dict:
    course = (
        Course.objects.filter(is_published=True, teacher__username="teacher1")
        .order_by("id")
        .first()
    )
    if course is None:
        raise RuntimeError("未找到已发布课程，请先运行: python manage.py seed_demo")
    assignment = Assignment.objects.filter(course=course).order_by("id").first()
    if assignment is None:
        raise RuntimeError("未找到作业，请先运行 seed_demo")
    submission = (
        AssignmentSubmission.objects.filter(assignment=assignment)
        .select_related("student")
        .order_by("id")
        .first()
    )
    return {
        "course": course,
        "assignment": assignment,
        "submission": submission,
    }


def capture_all(base: str) -> None:
    ctx = _demo_context()
    course = ctx["course"]
    assignment = ctx["assignment"]
    submission = ctx["submission"]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport=VIEWPORT, locale="zh-CN")
        page = context.new_page()

        # 1 首页（未登录）
        context.clear_cookies()
        page.goto(f"{base}/")
        _shot(page, FIGURES_DIR / "screen_home.png")

        # 2 课程详情（未登录可浏览）
        page.goto(f"{base}/courses/{course.id}/")
        _shot(page, FIGURES_DIR / "screen_course_detail.png")

        # 3 学生仪表盘
        _login_student(page, base)
        page.goto(f"{base}/accounts/student/dashboard/")
        page.wait_for_selector("#activityChart", state="visible", timeout=15000)
        _shot(page, FIGURES_DIR / "screen_student_dashboard.png")

        # 4 教师工作台（含 Chart.js 与各课程选课人数）
        context.clear_cookies()
        _login_teacher(page, base)
        page.goto(f"{base}/accounts/teacher/dashboard/")
        page.wait_for_timeout(1200)
        if page.locator("#enrollChart").count():
            page.wait_for_selector("#enrollChart", state="visible", timeout=10000)
        _shot(page, FIGURES_DIR / "screen_teacher_dashboard.png")

        # 5 学生作业提交页（已选课、可上传）
        context.clear_cookies()
        _login_student(page, base, "student1")
        if not Enrollment.objects.filter(course=course, student__username="student1").exists():
            Enrollment.objects.get_or_create(
                student=User.objects.get(username="student1"),
                course=course,
            )
        page.goto(f"{base}/assignments/{assignment.id}/submit/")
        _shot(page, FIGURES_DIR / "screen_assignment_submit.png")

        # 6 教师批改页（评分 + 评语）
        context.clear_cookies()
        _login_teacher(page, base)
        if submission:
            page.goto(
                f"{base}/teacher/assignments/submissions/{submission.id}/grade/"
            )
        else:
            page.goto(f"{base}/teacher/assignments/{assignment.id}/submissions/")
        _shot(page, FIGURES_DIR / "screen_assignment_grading.png")

        # 7 RBAC 越权拦截
        context.clear_cookies()
        _login_student(page, base, "student1")
        page.goto(f"{base}/teacher/courses/")
        page.wait_for_url(f"{base}/", timeout=10000)
        page.wait_for_selector(".messages .message", timeout=10000)
        _shot(page, FIGURES_DIR / "screen_rbac_block.png")

        browser.close()

    print(f"\n全部截图已保存到: {FIGURES_DIR}")


def _start_live_server() -> str:
    from django.test.testcases import LiveServerThread

    setup_test_environment()
    connection.creation.create_test_db(verbosity=0, autoclobber=True, serialize=False)
    call_command("seed_demo", verbosity=0)
    server = LiveServerThread("127.0.0.1", 0)
    server.daemon = True
    server.start()
    server.ready.wait()
    return server.url


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--base",
        default="",
        help="已运行的 runserver 地址，例如 http://127.0.0.1:8000",
    )
    args = parser.parse_args()

    if args.base:
        base = args.base.rstrip("/")
        capture_all(base)
        return

    print("[setup] 创建测试库并 seed_demo …")
    base = _start_live_server()
    print(f"[server] {base}")
    try:
        capture_all(base)
    finally:
        connection.creation.destroy_test_db(old_database_name="", verbosity=0)


if __name__ == "__main__":
    main()
