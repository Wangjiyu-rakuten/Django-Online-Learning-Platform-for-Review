"""
Reusable CBV Mixins for role-based access control, pagination, and course ownership.
"""
import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect

logger = logging.getLogger(__name__)


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Base mixin that checks user role from UserProfile."""
    required_role = None

    def test_func(self):
        profile = getattr(self.request.user, "profile", None)
        ok = profile is not None and profile.role == self.required_role
        logger.debug(
            "cbv_role_check user=%s required=%s actual=%s pass=%s",
            getattr(self.request.user, "username", "anonymous"),
            self.required_role,
            getattr(profile, "role", None),
            ok,
        )
        return ok

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            # 已登录但角色不符，按越权处理（error 级）
            logger.error(
                "cbv_role_access_denied user=%s expected=%s path=%s",
                self.request.user.username, self.required_role, self.request.path,
            )
            if self.required_role == "student":
                messages.error(
                    self.request,
                    "该功能仅限学生使用，请使用学生账号从学生端登录，或返回首页。",
                )
            elif self.required_role == "teacher":
                messages.error(
                    self.request,
                    "该功能仅限教师使用，请使用教师账号从教师端登录，或返回首页。",
                )
            else:
                messages.error(self.request, "你没有访问该页面的权限。")
            return redirect("/")
        logger.warning(
            "cbv_role_anonymous_access path=%s required=%s",
            self.request.path, self.required_role,
        )
        return super().handle_no_permission()


class StudentRequiredMixin(RoleRequiredMixin):
    """Only allow students."""
    required_role = "student"


class TeacherRequiredMixin(RoleRequiredMixin):
    """Only allow teachers."""
    required_role = "teacher"


class CourseOwnerMixin:
    """Ensures the current teacher owns the course referenced by `course_id` in URL kwargs."""

    def get_course(self):
        from courses.models import Course
        from django.shortcuts import get_object_or_404
        return get_object_or_404(Course, id=self.kwargs["course_id"], teacher=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["course"] = self.get_course()
        return ctx


class EnrollmentRequiredMixin:
    """Ensures the current user is enrolled in the course."""

    def get_enrollment_course(self):
        from courses.models import Course
        from django.shortcuts import get_object_or_404
        return get_object_or_404(Course, id=self.kwargs["course_id"])

    def dispatch(self, request, *args, **kwargs):
        from courses.models import Enrollment
        course = self.get_enrollment_course()
        if not Enrollment.objects.filter(course=course, student=request.user).exists():
            logger.warning(
                "enrollment_required_denied user=%s course_id=%s path=%s",
                getattr(request.user, "username", "anonymous"),
                course.id,
                request.path,
            )
            messages.error(request, "请先选课。")
            return redirect("course_detail", course_id=course.id)
        logger.debug(
            "enrollment_required_pass user=%s course_id=%s",
            request.user.username, course.id,
        )
        self._course = course
        return super().dispatch(request, *args, **kwargs)


class StandardPaginationMixin:
    """Provides consistent pagination across list views."""
    paginate_by = 12
