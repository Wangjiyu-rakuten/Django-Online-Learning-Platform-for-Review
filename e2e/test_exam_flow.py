"""考试提交流程 E2E。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_exam_in_window,
    add_lesson,
    enroll,
    login_student_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_submit_exam_during_valid_window(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    course = make_published_course(t, title="E2E考试课")
    add_lesson(course)
    ex = add_exam_in_window(course, title="E2E期末测")
    stu, u, p = make_student()
    enroll(stu, course)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/exams/{ex.id}/submit/")
    page.locator('textarea[name="answer_text"], #id_answer_text').first.fill(
        "E2E 考卷文字答案"
    )
    page.get_by_role("button", name="提交答卷").click()
    expect(page).to_have_url(
        f"{live_server.url}/courses/{course.id}/"
    )
