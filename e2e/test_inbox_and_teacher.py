"""站内信、教师端创建课程表单、数据分析页 E2E。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    login_teacher_page,
    make_published_course,
    make_teacher,
    make_student,
    login_student_page,
)


def test_inbox_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/inbox/")
    expect(page.get_by_role("heading", name="站内信箱")).to_be_visible()


def test_teacher_create_course_form_loads(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/create/")
    expect(page.get_by_role("heading", name="创建课程")).to_be_visible()


def test_teacher_analytics_page(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E分析课")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(
        f"{live_server.url}/teacher/courses/{c.id}/analytics/"
    )
    expect(page.get_by_role("heading", name="课程数据分析")).to_be_visible()
