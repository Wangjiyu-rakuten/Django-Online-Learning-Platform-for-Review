"""教师端仪表盘与课程管理入口 E2E。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import login_teacher_page, make_published_course, make_teacher


def test_teacher_login_sees_workspace_and_course(live_server, page: Page) -> None:
    t_user, username, password = make_teacher()
    course = make_published_course(
        t_user, title="E2E教师可见课程"
    )

    login_teacher_page(page, live_server.url, username, password)
    expect(page).to_have_url(f"{live_server.url}/accounts/teacher/dashboard/")
    expect(page.get_by_role("heading", name="教师工作台")).to_be_visible()

    page.goto(f"{live_server.url}/teacher/courses/")
    expect(page.get_by_text("E2E教师可见课程").first).to_be_visible()
    page.locator("article.card").filter(
        has_text="E2E教师可见课程"
    ).get_by_role("link", name="进入管理").click()
    expect(page).to_have_url(
        f"{live_server.url}/teacher/courses/{course.id}/"
    )
