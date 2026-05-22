"""E2E 共同配置：带事务的测试库 + 浏览器用例标记。"""
import os

# pytest-playwright 在「异步测试上下文」中跑用例时，live_server + transactional_db 会执行
# 同步数据库操作；不设此变量会触发 SynchronousOnlyOperation。仅用于本地/CI 的 E2E，勿在生产环境设置。
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "1")

import pytest

# 与 live_server 配合需 transaction=True
pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.e2e]
