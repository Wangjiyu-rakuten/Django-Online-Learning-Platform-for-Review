"""课程收藏、课程问答页、学习计划在浏览器中的基本路径。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    enroll,
    login_student_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_favorite_course_toggle_visible(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E收藏课")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/")
    # 先收藏
    page.get_by_role("link", name="收藏课程").click()
    expect(page).to_have_url(
        f"{live_server.url}/courses/{c.id}/"
    )
    expect(page.get_by_role("link", name="取消收藏")).to_be_visible()


def test_course_qa_list_reachable(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E问答课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/qa/")
    expect(page).to_have_url(
        f"{live_server.url}/courses/{c.id}/qa/"
    )
    expect(page.get_by_role("heading", name="课程问答")).to_be_visible()


def test_study_plans_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/study-plans/")
    expect(page.get_by_role("heading", name="我的学习计划")).to_be_visible()
