"""学生端各功能页可打开（冒烟，验证登录后路由可访问）。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    enroll,
    login_student_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_my_courses_page(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E我课里展示的课")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/my-courses/")
    expect(page.get_by_role("heading", name="我的课程")).to_be_visible()
    expect(page.get_by_text("E2E我课里展示的课").first).to_be_visible()


def test_course_calendar_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/calendar/")
    expect(page.get_by_role("heading", name="学习日历")).to_be_visible()


def test_notifications_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/notifications/")
    expect(page).to_have_url(
        f"{live_server.url}/accounts/notifications/"
    )
    expect(page.get_by_role("heading", name="通知中心")).to_be_visible()


def test_achievements_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/achievements/")
    expect(page.get_by_role("heading", name="成就勋章")).to_be_visible()


def test_account_settings_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/account/settings/")
    expect(page.get_by_role("heading", name="账户设置")).to_be_visible()


def test_learning_history_or_placeholder(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/student/history/")
    expect(page.get_by_role("heading", name="学习记录")).to_be_visible()


def test_recommended_courses_page(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    make_published_course(t, title="E2E给推荐用")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/recommended/")
    expect(page).to_have_url(
        f"{live_server.url}/recommended/"
    )
    expect(page.get_by_role("heading", name="为你推荐")).to_be_visible()
