"""注册、登录、登出 E2E。"""
from __future__ import annotations

import uuid

from playwright.sync_api import Page, expect

from e2e.helpers import DEFAULT_PASSWORD, make_student


def test_signup_as_student_lands_on_dashboard(live_server, page: Page) -> None:
    u = f"e2e_new_{uuid.uuid4().hex[:10]}"
    page.goto(f"{live_server.url}/accounts/signup/")
    page.locator("#id_username").fill(u)
    page.locator("#id_email").fill(f"{u}@e2e.test")
    page.locator("#id_role").select_option("student")
    page.locator("#id_password1").fill(DEFAULT_PASSWORD)
    page.locator("#id_password2").fill(DEFAULT_PASSWORD)
    page.get_by_role("button", name="注册并登录").click()
    expect(page).to_have_url(f"{live_server.url}/accounts/student/dashboard/")
    expect(page.get_by_role("heading", name="学生学习中心")).to_be_visible()


def test_signup_as_teacher_lands_on_teacher_dashboard(
    live_server, page: Page
) -> None:
    u = f"e2e_treg_{uuid.uuid4().hex[:10]}"
    page.goto(f"{live_server.url}/accounts/signup/")
    page.locator("#id_username").fill(u)
    page.locator("#id_password1").fill(DEFAULT_PASSWORD)
    page.locator("#id_password2").fill(DEFAULT_PASSWORD)
    page.locator("#id_role").select_option("teacher")
    page.get_by_role("button", name="注册并登录").click()
    expect(page).to_have_url(f"{live_server.url}/accounts/teacher/dashboard/")
    expect(page.get_by_role("heading", name="教师工作台")).to_be_visible()


def test_student_login_logout_and_login_again(
    live_server, page: Page
) -> None:
    _user, username, password = make_student()
    page.goto(f"{live_server.url}/accounts/student/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="登录学生账号").click()
    expect(page).to_have_url(f"{live_server.url}/accounts/student/dashboard/")

    page.goto(f"{live_server.url}/accounts/logout/")
    expect(page).to_have_url(f"{live_server.url}/")

    page.goto(f"{live_server.url}/accounts/student/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="登录学生账号").click()
    expect(page).to_have_url(f"{live_server.url}/accounts/student/dashboard/")
