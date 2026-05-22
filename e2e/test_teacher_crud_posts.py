"""教师端关键 CRUD 表单 POST 流程（创建并验证落库 + UI 上可见）。"""
from __future__ import annotations

import uuid
from datetime import timedelta

from django.utils import timezone
from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_assignment,
    add_lesson,
    add_study_group,
    enroll,
    login_student_page,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_teacher_creates_course_via_form(live_server, page: Page) -> None:
    _t, u, p = make_teacher()
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/create/")
    title = f"E2E新建课{uuid.uuid4().hex[:6]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 自动创建的课程")
    page.locator("#id_price").fill("0")
    page.get_by_role("button", name="保存课程").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_edits_course_title(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E原标题")
    login_teacher_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/teacher/courses/{c.id}/edit/")
    new_title = f"E2E改后标题{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(new_title)
    page.get_by_role("button", name="保存课程").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_role("heading", name=new_title)).to_be_visible()


def test_teacher_adds_lesson_to_course(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E加课时课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/lessons/add/")
    page.locator("#id_title").fill("E2E_第一课时")
    page.locator("#id_order").fill("1")
    page.get_by_role("button", name="保存课时").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_text("E2E_第一课时").first).to_be_visible()


def test_teacher_creates_assignment(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E作业课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/assignments/add/")
    title = f"E2E作业{uuid.uuid4().hex[:5]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 作业说明")
    page.get_by_role("button", name="发布作业").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_creates_exam(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E考试课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/exams/add/")
    title = f"E2E考试{uuid.uuid4().hex[:5]}"
    start = (timezone.now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    end = (timezone.now() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 考试说明")
    page.locator("#id_start_time").fill(start)
    page.locator("#id_end_time").fill(end)
    page.get_by_role("button", name="发布考试").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_publishes_announcement_and_student_sees_it(
    live_server, page: Page
) -> None:
    t, t_u, t_p = make_teacher()
    c = make_published_course(t, title="E2E公告课")
    stu, s_u, s_p = make_student()
    enroll(stu, c)

    login_teacher_page(page, live_server.url, t_u, t_p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/announcements/add/")
    title = f"E2E公告{uuid.uuid4().hex[:5]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_content").fill("E2E 公告正文，重要通知！")
    page.get_by_role("button", name="发布公告").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.locator(".messages .message").first).to_contain_text("公告发布成功")

    # 切换到学生身份验证公告可见
    page.goto(f"{live_server.url}/accounts/logout/")
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_creates_course_event(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E日历课")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/events/add/")
    title = f"E2E事件{uuid.uuid4().hex[:5]}"
    start = (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    end = (timezone.now() + timedelta(days=1, hours=2)).strftime("%Y-%m-%dT%H:%M")
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 日历事件")
    page.locator("#id_start_time").fill(start)
    page.locator("#id_end_time").fill(end)
    page.get_by_role("button", name="创建事件").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.locator(".messages .message").first).to_contain_text("日历事件已创建")


def test_teacher_uploads_link_resource(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E资源课")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/resources/add/")
    title = f"E2E资源{uuid.uuid4().hex[:5]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_resource_type").select_option("link")
    page.locator("#id_link").fill("https://example.com/e2e-handout")
    page.get_by_role("button", name="上传", exact=True).click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_creates_poll_with_options(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E投票课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/poll/create/")
    title = f"E2E投票{uuid.uuid4().hex[:5]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 投票说明")
    # 默认渲染 4 个 option_text，前两个填值
    option_inputs = page.locator('input[name="option_text"]')
    option_inputs.nth(0).fill("赞成")
    option_inputs.nth(1).fill("反对")
    page.get_by_role("button", name="创建投票").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_creates_checkin_normal(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E签到课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/checkin/create/")
    title = f"E2E普通签到{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_checkin_type").select_option("normal")
    page.locator("#id_expire_minutes").fill("5")
    page.get_by_role("button", name="发起签到").click()
    expect(page).to_have_url(
        # 重定向到 checkin detail 页（动态 id）
        page.url  # 用 page.url 占位会比较脆，下面用 heading 验证
    )
    expect(page.get_by_role("heading", name=title)).to_be_visible()


def test_teacher_creates_quiz_and_adds_question(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E测验课")
    add_lesson(c, order=1)
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/quiz/create/")
    quiz_title = f"E2E章测{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(quiz_title)
    page.locator("#id_description").fill("E2E 测验说明")
    page.locator("#id_pass_score").fill("60")
    page.get_by_role("button", name="创建测验").click()
    # 跳转到题目管理页
    expect(page.get_by_role("heading", name=f"{quiz_title} - 题目管理")).to_be_visible()

    # 添加一道单选题
    page.locator("#id_question_type").select_option("single")
    page.locator("#id_content").fill("1+1 等于几？")
    page.locator("#id_option_a").fill("2")
    page.locator("#id_option_b").fill("3")
    page.locator("#id_correct_answer").fill("A")
    page.locator("#id_points").fill("10")
    page.get_by_role("button", name="添加题目").click()
    expect(page.locator(".messages .message").first).to_contain_text("题目已添加")
    expect(page.get_by_text("已有题目（1题）")).to_be_visible()


def test_teacher_creates_outline_node(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E大纲课2")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/outline/")
    title = f"E2E章节{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(title)
    page.locator("#id_description").fill("E2E 大纲节点说明")
    page.locator("#id_order").fill("1")
    page.get_by_role("button", name="添加节点").click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/outline/")
    expect(page.get_by_text(title).first).to_be_visible()


def test_teacher_creates_study_group_via_form(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E小组创建课")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/courses/{c.id}/groups/")
    name = f"E2E_组_{uuid.uuid4().hex[:4]}"
    page.locator('input[name="group_name"]').fill(name)
    page.get_by_role("button", name="创建", exact=True).click()
    expect(page).to_have_url(f"{live_server.url}/teacher/courses/{c.id}/groups/")
    expect(page.get_by_text(name).first).to_be_visible()


def test_teacher_creates_group_task(live_server, page: Page) -> None:
    t, u, p = make_teacher()
    c = make_published_course(t, title="E2E组任务课")
    grp = add_study_group(c, "E2E组A")
    login_teacher_page(page, live_server.url, u, p)
    page.goto(f"{live_server.url}/teacher/groups/{grp.id}/task/create/")
    expect(page.get_by_role("heading", name="发布小组任务")).to_be_visible()
    task_title = f"E2E协作任务{uuid.uuid4().hex[:4]}"
    page.locator("#id_title").fill(task_title)
    page.locator("#id_description").fill("E2E 任务详情")
    page.get_by_role("button", name="发布任务").click()
    expect(page).to_have_url(
        f"{live_server.url}/teacher/courses/{c.id}/groups/"
    )
    expect(page.get_by_text(task_title).first).to_be_visible()


def test_teacher_grade_assignment_round_trip(live_server, page: Page) -> None:
    """教师批改作业 + 学生在课程详情看到成绩与评语。"""
    t, t_u, t_p = make_teacher()
    c = make_published_course(t, title="E2E批改回路课")
    add_lesson(c)
    hw = add_assignment(c, title="E2E回路作业")
    stu, s_u, s_p = make_student()
    enroll(stu, c)

    # 学生先提交一次
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/assignments/{hw.id}/submit/")
    page.locator("#id_answer_text").fill("E2E 学生提交内容")
    page.get_by_role("button", name="提交作业").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    page.goto(f"{live_server.url}/accounts/logout/")

    # 教师批改
    login_teacher_page(page, live_server.url, t_u, t_p)
    page.goto(f"{live_server.url}/teacher/assignments/{hw.id}/submissions/")
    expect(page.get_by_role("heading", name="作业提交情况")).to_be_visible()
    page.get_by_role("link", name="批改").first.click()
    page.locator("#id_grade").fill("95.5")
    page.locator("#id_feedback").fill("E2E 教师评语：很好")
    page.get_by_role("button", name="保存成绩和评语").click()
    expect(page).to_have_url(
        f"{live_server.url}/teacher/assignments/{hw.id}/submissions/"
    )
    expect(page.locator(".card").first).to_contain_text("95.5")
    page.goto(f"{live_server.url}/accounts/logout/")

    # 学生在课程详情看到成绩
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_text("95.50").first).to_be_visible()
    expect(page.get_by_text("E2E 教师评语：很好").first).to_be_visible()
