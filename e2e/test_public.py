"""无需登录的公开页 smoke。"""
from __future__ import annotations

import re

from playwright.sync_api import Page, expect


def test_home_loads(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/")
    expect(page).to_have_title(re.compile("在线学习平台"))
    expect(page.get_by_text("在线学习平台").first).to_be_visible()


def test_unauthenticated_courses_redirects_to_login(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/courses/")
    # next 可能为 /courses/ 或经编码，只断言登录页与重定向目标
    expect(page).to_have_url(
        re.compile(
            re.escape(f"{live_server.url}/accounts/student/login/")
            + r"\?next=.*courses"
        )
    )


def test_admin_login_page_reachable(live_server, page: Page) -> None:
    page.goto(f"{live_server.url}/admin/login/")
    expect(page.locator("input[name=username]")).to_be_visible()
