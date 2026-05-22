"""
Django 默认在「无 test 参数」时从项目根目录 discover（`.`），会误收集根目录的 e2e/。
浏览器 E2E 请用 pytest 运行；本项目的单元测试只放在 accounts、courses 应用中。
"""
from django.test.runner import DiscoverRunner


class AppOnlyDiscoverRunner(DiscoverRunner):
    def run_tests(self, test_labels, **kwargs):
        if not test_labels:
            test_labels = ("accounts", "courses")
        return super().run_tests(test_labels, **kwargs)
