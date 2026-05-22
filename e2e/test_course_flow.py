"""选课、课程详情、作业提交（学生侧）E2E。"""
from __future__ import annotations

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_assignment,
    add_lesson,
    enroll,
    login_student_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_browse_course_list_and_open_detail(live_server, page: Page) -> None:
    t_user, _tname, _tpw = make_teacher()
    course = make_published_course(t_user, title="E2E唯一标题浏览课")
    add_lesson(course)

    stu, username, password = make_student()
    login_student_page(page, live_server.url, username, password)

    page.goto(f"{live_server.url}/courses/")
    expect(page).to_have_url(f"{live_server.url}/courses/")
    page.get_by_text("E2E唯一标题浏览课").first.click()
    expect(page).to_have_url(
        f"{live_server.url}/courses/{course.id}/"
    )
    expect(page.get_by_text("E2E唯一标题浏览课").first).to_be_visible()


def test_enroll_from_course_detail(live_server, page: Page) -> None:
    t_user, _t, _p = make_teacher()
    course = make_published_course(t_user, title="E2E选课专用课")
    add_lesson(course)
    stu, username, password = make_student()
    login_student_page(page, live_server.url, username, password)

    page.goto(f"{live_server.url}/courses/{course.id}/")
    page.get_by_role("link", name="选这门课").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{course.id}/")
    expect(page.get_by_text("已选课程", exact=True)).to_be_visible()


def test_submit_assignment_after_enroll(live_server, page: Page) -> None:
    t_user, _, _ = make_teacher()
    course = make_published_course(t_user, title="E2E作业课")
    add_lesson(course)
    _hw = add_assignment(course, title="E2E_hw_title")

    stu, username, password = make_student()
    enroll(stu, course)

    login_student_page(page, live_server.url, username, password)
    page.goto(f"{live_server.url}/assignments/{_hw.id}/submit/")

    page.locator('textarea[name="answer_text"], #id_answer_text').first.fill(
        "E2E 作业答案 from Playwright"
    )
    page.get_by_role("button", name="提交作业").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{course.id}/")


def test_mark_lesson_complete(live_server, page: Page) -> None:
    t_user, _, _ = make_teacher()
    course = make_published_course(t_user, title="E2E进度课")
    les = add_lesson(course, order=1)
    stu, username, password = make_student()
    enroll(stu, course)

    login_student_page(page, live_server.url, username, password)
    # GET 式标记完成
    page.goto(f"{live_server.url}/lessons/{les.id}/complete/")
    expect(page).to_have_url(f"{live_server.url}/courses/{course.id}/")
