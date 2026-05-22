"""教师批改作业 E2E。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_assignment,
    add_lesson,
    add_submission,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_teacher_grades_pending_submission(live_server, page: Page) -> None:
    t, username, password = make_teacher()
    course = make_published_course(t, title="E2E批改课")
    add_lesson(course)
    asg = add_assignment(course, title="E2E待改作业")
    stu, _, _ = make_student()
    sub = add_submission(asg, stu)

    login_teacher_page(page, live_server.url, username, password)
    page.goto(
        f"{live_server.url}/teacher/assignments/submissions/{sub.id}/grade/"
    )
    expect(
        page.get_by_role("heading", name="批改作业：E2E待改作业", exact=True)
    ).to_be_visible()

    page.locator("#id_grade").fill("88")
    page.locator("#id_feedback").fill("E2E 评语通过")
    page.get_by_role("button", name="保存成绩和评语").click()
    expect(page).to_have_url(
        f"{live_server.url}/teacher/assignments/{asg.id}/submissions/"
    )
