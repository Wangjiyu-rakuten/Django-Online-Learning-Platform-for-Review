"""课程评价、讨论发帖与点赞的端到端流程（仅选课学生可参与）。"""
from __future__ import annotations

import uuid

from playwright.sync_api import Page, expect

from e2e.helpers import (
    add_lesson,
    enroll,
    login_student_page,
    login_teacher_page,
    make_published_course,
    make_student,
    make_teacher,
)


def test_enrolled_student_posts_course_review(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E评价课")
    add_lesson(c)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    expect(page.locator('input[name="form_type"][value="review"]')).to_have_count(1)
    # star-rating 的 input 被 CSS 隐藏，需要点击对应 label
    page.locator("label[for='rating-5']").click()
    review_text = f"E2E 评价内容 {uuid.uuid4().hex[:6]}"
    page.locator("#id_comment").fill(review_text)
    page.get_by_role("button", name="保存评价").click()

    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    # 评分汇总区域至少显示 5.0/5
    expect(page.get_by_text("5.0/5").first).to_be_visible()


def test_unenrolled_student_cannot_see_review_form(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未选课评价课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    # 未选课时不应渲染 review 表单 hidden input
    expect(page.locator('input[name="form_type"][value="review"]')).to_have_count(0)
    expect(page.get_by_text("选课后可以对课程进行评分和评价。")).to_be_visible()


def test_enrolled_student_posts_discussion(live_server, page: Page) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E讨论课")
    add_lesson(c)
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    text = f"E2E 讨论 {uuid.uuid4().hex[:8]}"
    # 课程详情页底部讨论 form 的 textarea 是 DiscussionForm 渲染出的 #id_content
    page.locator("#id_content").fill(text)
    page.get_by_role("button", name="发表讨论").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_text(text).first).to_be_visible()


def test_enrolled_student_likes_discussion(live_server, page: Page) -> None:
    """点赞链接的 toggle：从 ♥ 0 -> ♥ 1。"""
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E点赞课")
    stu, u, p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    page.locator("#id_content").fill("先发一条用于点赞")
    page.get_by_role("button", name="发表讨论").click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")

    # 初始时点赞数为 0
    like_anchor = page.locator(".discussion-item a", has_text="♥").first
    expect(like_anchor).to_contain_text("0")
    like_anchor.click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(
        page.locator(".discussion-item a", has_text="♥").first
    ).to_contain_text("1")


def test_unenrolled_student_cannot_post_discussion_ui(
    live_server, page: Page
) -> None:
    t, _, _ = make_teacher()
    c = make_published_course(t, title="E2E未选课讨论课")
    stu, u, p = make_student()
    login_student_page(page, live_server.url, u, p)

    page.goto(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_text("选课后可以参与课程讨论。")).to_be_visible()
    # 没有发表讨论的提交按钮
    expect(page.get_by_role("button", name="发表讨论")).to_have_count(0)


def test_teacher_can_pin_discussion(live_server, page: Page) -> None:
    """教师可以置顶 / 取消置顶讨论（仅教师按钮可见）。"""
    t, t_u, t_p = make_teacher()
    c = make_published_course(t, title="E2E置顶课")
    stu, s_u, s_p = make_student()
    enroll(stu, c)
    login_student_page(page, live_server.url, s_u, s_p)
    page.goto(f"{live_server.url}/courses/{c.id}/")
    page.locator("#id_content").fill("需要被教师置顶的帖子")
    page.get_by_role("button", name="发表讨论").click()
    page.goto(f"{live_server.url}/accounts/logout/")

    login_teacher_page(page, live_server.url, t_u, t_p)
    page.goto(f"{live_server.url}/courses/{c.id}/")
    page.get_by_role("button", name="置顶").first.click()
    expect(page).to_have_url(f"{live_server.url}/courses/{c.id}/")
    expect(page.get_by_text("📌 置顶").first).to_be_visible()
