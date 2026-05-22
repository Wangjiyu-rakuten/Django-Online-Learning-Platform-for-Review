"""异常路径与负样例：未登录跳转、越权拦截、过期/未开始/未选课、自我私信等。"""
from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from courses.models import Course

from e2e.helpers import (
    add_assignment,
    add_assignment_past_due,
    add_exam_in_window,
    add_exam_not_started,
    add_exam_past_window,
    add_lesson,
    add_study_group,
    add_study_plan,
    enroll,
    login_student_page,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_unauth_my_courses_redirects_to_login(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/my-courses/")
    expect(page).to_have_url(
        re.compile(
            re.escape(f"{live_server.url}/accounts/student/login/")
            + r"\?next=.*my-courses"
        )
    )


def test_unauth_inbox_redirects_to_login(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/inbox/")
    expect(page).to_have_url(
        re.compile(
            re.escape(f"{live_server.url}/accounts/student/login/")
            + r"\?next=.*inbox"
        )
    )


def test_unauth_teacher_dashboard_redirects(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/accounts/teacher/dashboard/")
    expect(page).to_have_url(
        re.compile(
            re.escape(f"{live_server.url}/accounts/student/login/")
            + r"\?next=.*dashboard"
        )
    )


def test_student_cannot_open_teacher_grade_page(live_server, page: Page) -> None:
    """学生访问教师批改页应被 teacher_required 拦截。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E越权批改课")
    hw = add_assignment(c, title="E2E作业越权")
    stu_alt, _, _ = make_student()
    from e2e.helpers import add_submission
    sub = add_submission(hw, stu_alt)

    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(
        f"{live_server.url}/teacher/assignments/submissions/{sub.id}/grade/"
    )
    expect(page).to_have_url(f"{live_server.url}/")
    expect(page.locator(".messages .message").first).to_contain_text("教师")


def test_teacher_cannot_open_student_only_pages(live_server, page: Page) -> None:
    """教师访问学生专属页（我的课程/学习计划等）被 student_required 拦截。"""
    _, u, p = make_teacher()
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/my-courses/")
    expect(page).to_have_url(f"{live_server.url}/")
    expect(page.locator(".messages .message").first).to_contain_text("学生")

    page.goto(f"{live_server.url}/study-plans/")
    expect(page).to_have_url(f"{live_server.url}/")


def test_unpublished_course_not_in_list(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    Course.objects.create(
        title="E2E未上架隐形课",
        teacher=t,
        description="不应被学生看到",
        is_published=False,
    )
    _stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/")
    expect(page.get_by_text("E2E未上架隐形课")).to_have_count(0)


def test_unenrolled_student_cannot_submit_assignment(
    live_server, page: Page
) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未选课作业课")
    hw = add_assignment(c, title="E2E未选课作业")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/assignments/{hw.id}/submit/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("未选修该课程")


def test_overdue_assignment_blocks_submit(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E过期作业课")
    hw = add_assignment_past_due(c, title="E2E过期作业")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/assignments/{hw.id}/submit/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("已超过截止时间")


def test_unenrolled_student_cannot_submit_exam(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未选课考试课")
    ex = add_exam_in_window(c, title="E2E未选课考试")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/exams/{ex.id}/submit/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("未选修该课程")


def test_exam_not_started_blocks_submit(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未开始考试课")
    ex = add_exam_not_started(c, title="E2E未开始考试")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/exams/{ex.id}/submit/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("考试尚未开始")


def test_exam_ended_blocks_submit(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E已结束考试课")
    ex = add_exam_past_window(c, title="E2E已结束考试")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/exams/{ex.id}/submit/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("考试已结束")


def test_student_cannot_edit_others_plan(live_server, page: Page) -> None:
    """学生 A 编辑学生 B 的学习计划应该 404。"""
    a, _, _ = make_student()
    b_plan = add_study_plan(a, title="E2E别人计划")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    resp = page.context.request.get(
        f"{live_server.url}/study-plans/{b_plan.id}/edit/"
    )
    assert resp.status == 404


def test_student_cannot_open_other_group(live_server, page: Page) -> None:
    """非组员访问小组详情应被拦截。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E非组员课")
    grp = add_study_group(c, "E2E_X组")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/groups/{grp.id}/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("不是该小组成员")


def test_message_to_self_blocked(live_server, page: Page) -> None:
    """发给自己应被拒绝。"""
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/inbox/compose/")
    page.locator('input[name="receiver_username"]').fill(u)
    page.locator("#id_subject").fill("自言自语")
    page.locator("#id_content").fill("内容")
    page.get_by_role("button", name="发送").click()
    expect(page.locator(".message-error").first).to_contain_text("不能给自己发消息")


def test_get_request_to_destructive_url_returns_405(
    live_server, page: Page
) -> None:
    """删除/关闭等危险操作仅接受 POST，GET 应返回 405。"""
    t, t_u, t_p = make_teacher()
    c = make_published_course(t, title="E2E删除课")
    lesson = add_lesson(c, order=1)
    login_teacher_page(page, live_server.url, t_u, t_p)
    resp = page.context.request.get(
        f"{live_server.url}/teacher/lessons/{lesson.id}/delete/"
    )
    assert resp.status == 405


def test_qa_create_blocked_without_enroll(live_server, page: Page) -> None:
    """学生未选课尝试提问，被重定向到课程详情并给出错误。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未选课提问课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/qa/ask/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".message-error").first).to_contain_text("需要选课后才能提问")


def test_course_detail_anonymous_redirects(live_server, page: Page) -> None:
    """未登录访问课程详情应跳转到登录页。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E游客课")
    page.goto(f"{live_server.url}/courses/{c.id}/")
    expect(page).to_have_url(
        re.compile(
            re.escape(f"{live_server.url}/accounts/student/login/")
            + r"\?next=.*courses"
        )
    )


def test_teacher_other_course_lesson_add_returns_404(
    live_server, page: Page
) -> None:
    """教师不能给别的老师的课程添加课时（404）。"""
    other, _, _ = make_teacher()
    other_c = make_published_course(other, title="E2E别人课")
    _t, u, p = make_teacher()
    login_teacher_page(page, live_server.url, u, p)
    resp = page.context.request.get(
        f"{live_server.url}/teacher/courses/{other_c.id}/lessons/add/"
    )
    assert resp.status == 404
