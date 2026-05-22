"""补充 E2E：覆盖更多学生/教师路由与关键表单（与既有用例互补）。"""
from __future__ import annotations

import re
import uuid
from datetime import date, timedelta

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_assignment,
    add_checkin,
    add_exam_in_window,
    add_exam_submission,
    add_group_task,
    add_lesson,
    add_link_resource,
    add_message,
    add_outline_root,
    add_poll_with_options,
    add_quiz_with_single_question,
    add_study_group,
    enroll,
    login_student_page,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_student_dashboard(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/student/dashboard/")
    expect(page.get_by_role("heading", name="学生学习中心")).to_be_visible()


def test_student_course_list_when_logged_in(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    make_published_course(t, title="E2E列表可见课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/")
    expect(page.get_by_role("heading", name="所有课程")).to_be_visible()
    expect(page.get_by_text("E2E列表可见课").first).to_be_visible()


def test_my_certificates_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/my-certificates/")
    expect(page.get_by_role("heading", name="我的证书")).to_be_visible()


def test_my_notes_page(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/my-notes/")
    expect(page.get_by_role("heading", name="我的笔记")).to_be_visible()


def test_lesson_notes_page(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E笔记课")
    les = add_lesson(c, order=1)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/lessons/{les.id}/notes/")
    expect(page.get_by_role("heading", name="学习笔记")).to_be_visible()


def test_study_plan_create_post(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/study-plans/create/")
    expect(page.get_by_role("heading", name="创建学习计划")).to_be_visible()
    start = date.today()
    end = start + timedelta(days=30)
    page.locator("#id_title").fill(f"E2E计划{uuid.uuid4().hex[:6]}")
    page.locator("#id_description").fill("答辩前冲刺")
    page.locator("#id_weekly_hours").fill("5")
    page.locator("#id_weekly_lessons").fill("3")
    page.locator("#id_start_date").fill(start.isoformat())
    page.locator("#id_end_date").fill(end.isoformat())
    page.get_by_role("button", name="保存计划").click()
    expect(page).to_have_url(f"{live_server.url}/study-plans/")
    expect(page.get_by_role("heading", name="我的学习计划")).to_be_visible()


def test_course_qa_create_redirects_to_detail(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E问答发帖课")
    add_lesson(c)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/qa/ask/")
    expect(page.get_by_role("heading", name="提问")).to_be_visible()
    qtitle = f"E2E问题{uuid.uuid4().hex[:6]}"
    page.locator("#id_title").fill(qtitle)
    page.locator("#id_content").fill("这是 E2E 自动提交的问题描述。")
    page.get_by_role("button", name="发布问题").click()
    expect(page).to_have_url(re.compile(rf"{re.escape(live_server.url)}/qa/\d+/"))
    expect(page.get_by_role("heading", name=qtitle)).to_be_visible()


def test_message_compose_and_detail(live_server, page: Page) -> None:
    t_user, tname, tpw = make_teacher()
    stu, sun, spw = make_student()
    msg = add_message(t_user, stu, subject="E2E站内信主题", content="正文一条")
    login_student_page(page, live_server.url, sun, spw)
    page.goto(f"{live_server.url}/inbox/{msg.id}/")
    expect(page.get_by_role("heading", name="E2E站内信主题")).to_be_visible()

    page.goto(f"{live_server.url}/inbox/compose/{t_user.id}/")
    expect(page.get_by_role("heading", name="写信")).to_be_visible()
    page.locator("#id_subject").fill("回复老师")
    page.locator("#id_content").fill("E2E 回复内容")
    page.get_by_role("button", name="发送").click()
    expect(page).to_have_url(f"{live_server.url}/inbox/")


def test_inbox_sent_tab(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/inbox/?tab=sent")
    expect(page.get_by_role("heading", name="站内信箱")).to_be_visible()


def test_leaderboard_and_course_resources(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E排行资源课")
    add_lesson(c)
    add_link_resource(c, title="E2E外链资料")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/leaderboard/")
    expect(page.get_by_role("heading", name="课程排行榜")).to_be_visible()
    page.goto(f"{live_server.url}/courses/{c.id}/resources/")
    expect(page.get_by_role("heading", name="课程资源库")).to_be_visible()


def test_learning_report_and_task_panel(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E报告任务课")
    add_lesson(c)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/learning-report/")
    expect(page.get_by_role("heading", name="个人学习报告")).to_be_visible()
    page.goto(f"{live_server.url}/courses/{c.id}/tasks/")
    expect(page.get_by_role("heading", name="任务面板")).to_be_visible()


def test_course_outline(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E大纲课")
    add_outline_root(c, title="绪论")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/courses/{c.id}/outline/")
    expect(page.get_by_role("heading", name="课程大纲")).to_be_visible()


def test_study_duration_ranking_pages(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/study-ranking/")
    expect(page.get_by_role("heading", name="全站学习时长排行")).to_be_visible()


def test_study_duration_ranking_per_course(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E时长排行课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/study-ranking/{c.id}/")
    expect(
        page.get_by_role("heading", name=f"《{c.title}》学习时长排行")
    ).to_be_visible()


def test_poll_vote_flow(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E投票课")
    poll = add_poll_with_options(c, title="E2E满意度")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/poll/{poll.id}/")
    expect(page.get_by_role("heading", name="E2E满意度")).to_be_visible()
    page.locator('input[name="option"]').first.check()
    page.get_by_role("button", name="提交投票").click()
    expect(page.get_by_text("投票结果").first).to_be_visible()


def test_student_checkin_submit(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E签到课")
    ci = add_checkin(c, title="E2E限时签到")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/checkin/{ci.id}/")
    expect(page.get_by_role("heading", name="E2E限时签到")).to_be_visible()
    page.get_by_role("button", name="签到").click()
    expect(page.get_by_text("签到成功").first).to_be_visible()


def test_quiz_wrong_then_wrong_questions_page(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E测验错题课")
    les = add_lesson(c, order=1)
    quiz = add_quiz_with_single_question(c, les, title="E2E章节小测")
    q = quiz.quiz_questions.get()
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/quiz/{quiz.id}/take/")
    expect(page.get_by_role("heading", name="E2E章节小测")).to_be_visible()
    page.locator(f'input[name="q_{q.id}"][value="B"]').check()
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="提交答卷").click()
    expect(page.get_by_role("heading", name="测验结果")).to_be_visible()
    page.goto(f"{live_server.url}/wrong-questions/")
    expect(page.get_by_role("heading", name="错题本")).to_be_visible()


def test_student_group_detail_and_task_submit(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E小组课")
    stu, u, p = make_student()
    enroll(stu, c)
    grp = add_study_group(c, "E2E第一组", stu)
    task = add_group_task(grp, title="E2E协作任务")
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/groups/{grp.id}/")
    expect(page.get_by_role("heading", name="E2E第一组")).to_be_visible()
    page.goto(f"{live_server.url}/group-tasks/{task.id}/submit/")
    expect(page.get_by_role("heading", name="提交小组任务")).to_be_visible()
    page.locator("#id_content").fill("小组提交：E2E 内容")
    page.locator(".form-card button[type='submit']").click()
    expect(page).to_have_url(f"{live_server.url}/groups/{grp.id}/")


def test_v2_course_list_cbv(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    make_published_course(t, title="E2E_CBV列表课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/v2/courses/")
    expect(page.get_by_role("heading", name="所有课程")).to_be_visible()


def test_api_courses_browsable_after_login(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    make_published_course(t, title="E2E_API课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/api/courses/")
    expect(page).to_have_url(f"{live_server.url}/api/courses/")
    expect(page.get_by_text("E2E_API课").first).to_be_visible()


def test_notifications_type_filter(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/notifications/?type=assignment")
    expect(page.get_by_role("heading", name="通知中心")).to_be_visible()


def test_learning_history_kind_filter(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/accounts/student/history/?kind=lesson")
    expect(page.get_by_role("heading", name="学习记录")).to_be_visible()


def test_learning_history_export_csv_download(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    export_url = f"{live_server.url}/accounts/student/history/export/"
    meta = page.evaluate(
        """async (url) => {
            const r = await fetch(url, { credentials: 'same-origin' });
            const disposition = r.headers.get('content-disposition') || '';
            const ctype = r.headers.get('content-type') || '';
            const text = await r.text();
            return {
                ok: r.ok,
                disposition,
                ctype,
                row0: text.split('\\n')[0] || '',
            };
        }""",
        export_url,
    )
    assert meta["ok"] is True
    assert "attachment" in meta["disposition"].lower()
    assert "csv" in meta["ctype"].lower()
    assert "类型" in meta["row0"]


def test_teacher_lesson_add_form(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E加课时课")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/lessons/add/")
    expect(page.get_by_role("heading", name="添加课时")).to_be_visible()


def test_teacher_assignment_and_exam_create_forms(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E发布任务课")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/assignments/add/")
    expect(page.get_by_role("heading", name="发布作业")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/exams/add/")
    expect(page.get_by_role("heading", name="发布考试")).to_be_visible()


def test_teacher_announcement_and_event_forms(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E公告日历课")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/announcements/add/")
    expect(page.get_by_role("heading", name="发布公告")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/events/add/")
    expect(page.get_by_role("heading", name="添加日历事件")).to_be_visible()


def test_teacher_checkin_quiz_poll_outline_forms(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E互动课")
    add_lesson(c, order=1)
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/checkin/create/")
    expect(page.get_by_role("heading", name="发起课堂签到")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/quiz/create/")
    expect(page.get_by_role("heading", name="创建章节测验")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/poll/create/")
    expect(page.get_by_role("heading", name="创建投票/问卷")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/outline/")
    expect(page.get_by_role("heading", name="课程大纲管理")).to_be_visible()


def test_teacher_groups_manage_page(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E小组管理课")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/groups/")
    expect(page.get_by_role("heading", name="小组管理")).to_be_visible()


def test_teacher_course_edit_form(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E编辑课")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/edit/")
    expect(page.get_by_role("heading", name="编辑课程")).to_be_visible()


def test_teacher_assignment_submissions_list(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E提交列表课")
    add_lesson(c)
    hw = add_assignment(c, title="E2E列表作业")
    login_teacher_page(page, live_server.url, u, pw)
    page.goto(f"{live_server.url}/teacher/assignments/{hw.id}/submissions/")
    expect(page.get_by_role("heading", name="作业提交情况")).to_be_visible()


def test_teacher_exam_submissions_and_grade(live_server, page: Page) -> None:
    t, tname, tpw = make_teacher()
    c = make_published_course(t, title="E2E考试批改课")
    add_lesson(c)
    ex = add_exam_in_window(c, title="E2E期末")
    stu, _, _ = make_student()
    sub = add_exam_submission(ex, stu)
    login_teacher_page(page, live_server.url, tname, tpw)
    page.goto(f"{live_server.url}/teacher/exams/{ex.id}/submissions/")
    expect(page.get_by_role("heading", name="考试提交情况")).to_be_visible()
    page.goto(f"{live_server.url}/teacher/exams/submissions/{sub.id}/grade/")
    expect(page.get_by_role("heading", name="考试评分：E2E期末")).to_be_visible()
    page.locator("#id_score").fill("91")
    page.locator("#id_feedback").fill("E2E 考试评语")
    page.get_by_role("button", name="保存分数和评语").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/exams/{ex.id}/submissions/")


def test_teacher_export_grades_csv(live_server, page: Page) -> None:
    t, u, pw = make_teacher()
    c = make_published_course(t, title="E2E导出成绩课")
    login_teacher_page(page, live_server.url, u, pw)
    export_url = f"{live_server.url}/teacher/courses/{c.id}/export-grades/"
    meta = page.evaluate(
        """async (url) => {
            const r = await fetch(url, { credentials: 'same-origin' });
            const disposition = r.headers.get('content-disposition') || '';
            const ctype = r.headers.get('content-type') || '';
            const text = await r.text();
            return { ok: r.ok, disposition, ctype, row0: text.split('\\n')[0] || '' };
        }""",
        export_url,
    )
    assert meta["ok"] is True
    assert "attachment" in meta["disposition"].lower()
    assert "csv" in meta["ctype"].lower()
    assert "用户名" in meta["row0"]


def test_v2_learning_report_cbv(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/v2/learning-report/")
    expect(page.get_by_role("heading", name="个人学习报告")).to_be_visible()
