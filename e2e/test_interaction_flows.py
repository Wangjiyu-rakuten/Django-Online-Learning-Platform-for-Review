"""跨用户/多步交互闭环：问答、私信、测验通过、口令签到、学习计划 CRUD、收藏 toggle。"""
from __future__ import annotations

import re
import uuid
from datetime import date, timedelta

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_code_checkin,
    add_lesson,
    add_quiz_with_single_question,
    add_study_plan,
    enroll,
    login_student_page,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_qa_full_flow_ask_answer_resolve(live_server, page: Page) -> None:
    t, t_u, t_p = make_teacher()
    c = make_published_course(t, title="E2E问答闭环课")
    stu, s_u, s_p = make_student()
    enroll(stu, c)

    # 学生提问
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/courses/{c.id}/qa/ask/")
    qtitle = f"E2E问题闭环{uuid.uuid4().hex[:5]}"
    page.locator("#id_title").fill(qtitle)
    page.locator("#id_content").fill("E2E 问题详细描述")
    page.get_by_role("button", name="发布问题").click()
    expect(page).to_have_url(re.compile(rf"{re.escape(live_server.url)}/qa/\d+/"))
    qa_url = page.url
    page.goto(f"{live_server.url}/accounts/logout/")

    # 教师回答
    login_teacher_page(page, live_server.url, t_u, t_p)
    page.goto(qa_url)
    expect(page.get_by_role("heading", name=qtitle)).to_be_visible()
    page.locator("#id_content").fill("E2E 老师的回答")
    page.get_by_role("button", name="提交回答").click()
    expect(page).to_have_url(qa_url)
    expect(page.locator(".messages .message").first).to_contain_text("回答已提交")
    page.goto(f"{live_server.url}/accounts/logout/")

    # 学生回到问答页，采纳教师回答
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(qa_url)
    expect(page.get_by_text("E2E 老师的回答").first).to_be_visible()
    page.get_by_role("button", name="采纳此回答").click()
    expect(page.locator(".messages .message").first).to_contain_text("已采纳")
    expect(page.get_by_text("最佳回答").first).to_be_visible()
    expect(page.locator(".tag", has_text="已解决").first).to_be_visible()


def test_message_compose_round_trip(live_server, page: Page) -> None:
    t, t_u, t_p = make_teacher()
    stu, s_u, s_p = make_student()

    # 学生写信给老师
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/inbox/compose/{t.id}/")
    subject = f"E2E私信{uuid.uuid4().hex[:5]}"
    page.locator("#id_subject").fill(subject)
    page.locator("#id_content").fill("E2E 私信正文，老师请回复。")
    page.get_by_role("button", name="发送").click()
    expect(page).to_have_url(f"{live_server.url}/inbox/")
    expect(page.locator(".messages .message").first).to_contain_text("消息已发送")
    page.goto(f"{live_server.url}/accounts/logout/")

    # 教师收件箱看到这条未读
    login_teacher_page(page, live_server.url, t_u, t_p)
    page.goto(f"{live_server.url}/inbox/")
    expect(page.get_by_role("heading", name="站内信箱")).to_be_visible()
    expect(page.get_by_text(subject).first).to_be_visible()
    expect(page.locator(".tag", has_text="未读").first).to_be_visible()

    # 进入详情页，标记为已读
    page.get_by_text(subject).first.click()
    expect(page.get_by_role("heading", name=subject)).to_be_visible()
    page.goto(f"{live_server.url}/inbox/")
    expect(page.locator(".tag", has_text="未读")).to_have_count(0)


def test_quiz_passes_flow(live_server, page: Page) -> None:
    """学生答对单选题，测验结果应显示及格。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E测验及格课")
    les = add_lesson(c)
    quiz = add_quiz_with_single_question(c, les, title="E2E通过测验")
    q = quiz.quiz_questions.get()
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/quiz/{quiz.id}/take/")
    expect(page.get_by_role("heading", name="E2E通过测验")).to_be_visible()
    # 正确答案是 A
    page.locator(f'input[name="q_{q.id}"][value="A"]').check()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="提交答卷").click()
    expect(page.get_by_role("heading", name="测验结果")).to_be_visible()
    expect(page.get_by_text("及格", exact=True)).to_be_visible()


def test_code_checkin_wrong_then_correct(live_server, page: Page) -> None:
    """口令签到：错误口令被拒、正确口令成功。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E口令签到课")
    ci = add_code_checkin(c, code="E2E_SECRET")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/checkin/{ci.id}/")
    expect(page.get_by_role("heading", name=ci.title)).to_be_visible()

    # 错误口令
    page.locator('input[name="code"]').fill("WRONG_CODE")
    page.get_by_role("button", name="签到").click()
    expect(page.locator(".message-error").first).to_contain_text("口令不正确")

    # 正确口令
    page.locator('input[name="code"]').fill("E2E_SECRET")
    page.get_by_role("button", name="签到").click()
    expect(page.locator(".messages .message").first).to_contain_text("签到成功")
    expect(page.get_by_text("签到成功", exact=True)).to_be_visible()


def test_study_plan_create_edit_delete(live_server, page: Page) -> None:
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/study-plans/create/")
    title = f"E2E_计划_{uuid.uuid4().hex[:5]}"
    start = date.today()
    end = start + timedelta(days=14)
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 计划描述")
    page.locator("#id_weekly_hours").fill("8")
    page.locator("#id_weekly_lessons").fill("4")
    page.locator("#id_start_date").fill(start.isoformat())
    page.locator("#id_end_date").fill(end.isoformat())
    page.get_by_role("button", name="保存计划").click()
    expect(page).to_have_url(f"{live_server.url}/study-plans/")
    expect(page.get_by_text(title).first).to_be_visible()

    # 进入编辑页（locate 当前计划的"编辑"按钮）
    page.locator(".card", has_text=title).get_by_role(
        "link", name="编辑"
    ).click()
    expect(page.get_by_role("heading", name="编辑学习计划")).to_be_visible()
    new_title = f"E2E_计划_改_{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(new_title)
    # 重新设置日期，确保提交时格式正确（type=date 在某些浏览器/locale 下显示与提交格式不一致）
    page.locator("#id_start_date").fill(start.isoformat())
    page.locator("#id_end_date").fill(end.isoformat())
    page.get_by_role("button", name="保存计划").click()
    expect(page).to_have_url(f"{live_server.url}/study-plans/")
    expect(page.get_by_text(new_title).first).to_be_visible()

    # 删除（data-confirm 触发 confirm 对话框）
    page.once("dialog", lambda d: d.accept())
    page.locator(".card", has_text=new_title).get_by_role(
        "button", name="删除"
    ).click()
    expect(page).to_have_url(f"{live_server.url}/study-plans/")
    expect(page.get_by_text(new_title)).to_have_count(0)


def test_favorite_toggle_round_trip(live_server, page: Page) -> None:
    """收藏 → 取消收藏，按钮文字切换。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E收藏来回课")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    # 初始：未收藏，应该看到"收藏课程"
    expect(page.get_by_role("link", name="收藏课程")).to_be_visible()
    page.get_by_role("link", name="收藏课程").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    # 收藏后按钮变为"取消收藏"
    expect(page.get_by_role("link", name="取消收藏")).to_be_visible()
    page.get_by_role("link", name="取消收藏").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_role("link", name="收藏课程")).to_be_visible()


def test_assignment_resubmission_overwrites(live_server, page: Page) -> None:
    """学生可以更新作业提交内容。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E重提作业课")
    from e2e.helpers import add_assignment

    hw = add_assignment(c, title="E2E可重提作业")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/assignments/{hw.id}/submit/")
    page.locator("#id_answer_text").fill("第一次提交 v1")
    page.get_by_role("button", name="提交作业").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")

    # 重新提交
    page.goto(f"{live_server.url}/assignments/{hw.id}/submit/")
    page.locator("#id_answer_text").fill("第二次提交 v2")
    page.get_by_role("button", name="提交作业").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")

    # 后端验证：仅一条提交且内容是 v2
    from courses.models import AssignmentSubmission
    sub = AssignmentSubmission.objects.get(assignment=hw, student=stu)
    assert sub.answer_text == "第二次提交 v2"


def test_lesson_mark_complete_then_progress_shown(
    live_server, page: Page
) -> None:
    """标记课时完成后课程详情显示"已完成"。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E进度可视化课")
    les = add_lesson(c, order=1)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/lessons/{les.id}/complete/")
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator(".tag", has_text="已完成").first).to_be_visible()
    expect(page.locator(".tag", has_text="进度 1/1").first).to_be_visible()


def test_message_compose_to_invalid_user_shows_error(
    live_server, page: Page
) -> None:
    """收件人不存在时不应跳转，应给出错误提示。"""
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/inbox/compose/")
    page.locator('input[name="receiver_username"]').fill("__no_such_user__")
    page.locator("#id_subject").fill("E2E 错误收件人")
    page.locator("#id_content").fill("正文")
    page.get_by_role("button", name="发送").click()
    # compose 视图遇到找不到用户时仍渲染该页面
    expect(page.get_by_role("heading", name="写信")).to_be_visible()
    expect(page.locator(".message-error").first).to_contain_text("找不到该用户")


def test_create_existing_plan_then_view_progress_card(
    live_server, page: Page
) -> None:
    """预置一个学习计划，验证学习计划列表里看到统计字段。"""
    stu, u, p = make_student()
    plan = add_study_plan(stu, title="E2E预置计划")
    login_student_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/study-plans/")
    expect(page.get_by_role("heading", name="我的学习计划")).to_be_visible()
    expect(page.get_by_text(plan.title).first).to_be_visible()
    expect(page.get_by_text("周学时目标").first).to_be_visible()
