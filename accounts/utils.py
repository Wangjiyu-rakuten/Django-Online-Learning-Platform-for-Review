from functools import wraps
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

logger = logging.getLogger(__name__)


def role_required(expected_role: str):
    """
    简单的角色校验装饰器。
    依赖 UserProfile.role 字段：
      - "student"
      - "teacher"
    """

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            user = request.user
            profile = getattr(user, "profile", None)
            logger.debug(
                "role_check user=%s expected=%s actual=%s path=%s",
                getattr(user, "username", "anonymous"),
                expected_role,
                getattr(profile, "role", None),
                request.path,
            )
            if profile is None or profile.role != expected_role:
                # 用 error 等级记录被拒绝的访问（安全相关、值得告警）
                logger.error(
                    "role_access_denied user=%s expected_role=%s actual_role=%s path=%s",
                    getattr(user, "username", "anonymous"),
                    expected_role,
                    getattr(profile, "role", None),
                    request.path,
                )
                if user.is_authenticated and profile is not None:
                    if expected_role == "student":
                        messages.error(
                            request,
                            "该功能仅限学生使用，请使用学生账号从学生端登录，或返回首页。",
                        )
                    else:
                        messages.error(
                            request,
                            "该功能仅限教师使用，请使用教师账号从教师端登录，或返回首页。",
                        )
                else:
                    logger.warning(
                        "role_check_no_profile user=%s path=%s",
                        getattr(user, "username", "anonymous"),
                        request.path,
                    )
                    messages.error(request, "你没有访问该页面的权限。")
                return redirect("/")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


teacher_required = role_required("teacher")
student_required = role_required("student")


