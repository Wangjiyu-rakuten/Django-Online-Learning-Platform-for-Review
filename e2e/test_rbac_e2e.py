"""角色越权：教师访问学生专页、学生访问教师专页时应有拦截或重定向。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import login_student_page, login_teacher_page, make_student, make_teacher


def test_teacher_cannot_open_student_dashboard(live_server, page: Page) -> None:
    _, u, p = make_teacher()
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/student/dashboard/")
    expect(page).to_have_url(
        f"{live_server.url}/"
    )
    expect(page.locator(".messages .message").first).to_contain_text("学生")


def test_student_cannot_open_teacher_course_list(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/")
    expect(page).to_have_url(
        f"{live_server.url}/"
    )
    expect(page.locator(".messages .message").first).to_contain_text("教师")
