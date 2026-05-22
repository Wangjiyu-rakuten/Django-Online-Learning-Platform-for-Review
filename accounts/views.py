from datetime import timedelta
import csv
import json
import logging

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone

from courses.models import (
    Assignment,
    AssignmentSubmission,
    Course,
    CourseReview,
    Enrollment,
    Exam,
    ExamSubmission,
    LessonProgress,
)

from .forms import AccountForm, ProfileForm, SignupForm
from .utils import student_required, teacher_required
from .models import Notification, UserProfile

logger = logging.getLogger(__name__)


def _create_deadline_notifications_for_student(student):
    """
    为学生创建“作业即将到期 / 考试即将开始”的通知。
    简单实现：在学生进入首页时检查近 24 小时内的作业和考试。
    """

    now = timezone.now()
    soon = now + timedelta(hours=24)
    logger.debug(
        "deadline_notifications_scan user=%s window=[%s, %s]",
        student.username, now.isoformat(), soon.isoformat(),
    )

    # 即将到期但尚未提交的作业
    upcoming_assignments = (
        Assignment.objects.filter(
            course__enrollments__student=student,
            due_date__gt=now,
            due_date__lte=soon,
        )
        .exclude(submissions__student=student)
        .distinct()
    )
    created_assignment = 0
    for a in upcoming_assignments:
        link = reverse("assignment_submit", args=[a.id])
        title = f"作业即将到期：{a.title}"
        if not Notification.objects.filter(user=student, title=title, link=link).exists():
            Notification.objects.create(
                user=student,
                title=title,
                message=f"课程《{a.course.title}》的作业《{a.title}》将在 24 小时内到期。",
                link=link,
            )
            created_assignment += 1

    # 即将开始的考试（未提交）
    upcoming_exams = (
        Exam.objects.filter(
            course__enrollments__student=student,
            start_time__gt=now,
            start_time__lte=soon,
        )
        .exclude(submissions__student=student)
        .distinct()
    )
    created_exam = 0
    for e in upcoming_exams:
        link = reverse("exam_submit", args=[e.id])
        title = f"考试即将开始：{e.title}"
        if not Notification.objects.filter(user=student, title=title, link=link).exists():
            Notification.objects.create(
                user=student,
                title=title,
                message=f"课程《{e.course.title}》的考试《{e.title}》将在 24 小时内开始，请提前做好准备。",
                link=link,
            )
            created_exam += 1

    if created_assignment or created_exam:
        logger.info(
            "deadline_notifications_created user=%s assignments=%s exams=%s",
            student.username, created_assignment, created_exam,
        )
    else:
        logger.debug(
            "deadline_notifications_none user=%s",
            student.username,
        )



class StudentLoginView(LoginView):
    """
    学生登录入口
    """

    template_name = "accounts/student_login.html"

    def get_success_url(self):
        return reverse_lazy("student_dashboard")

    def form_valid(self, form):
        """
        限制只有“学生”角色的账户才能从学生入口登录。
        """
        user = form.get_user()
        profile = getattr(user, "profile", None)
        if not profile or profile.role != UserProfile.Role.STUDENT:
            logger.error(
                "student_login_role_mismatch user=%s actual_role=%s",
                user.username, getattr(profile, "role", None),
            )
            form.add_error(
                None,
                "该账号不是学生账号，请使用教师登录入口或联系管理员。",
            )
            return self.form_invalid(form)
        login(self.request, user)
        logger.info("student_login_success user=%s", user.username)
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        logger.warning(
            "student_login_failed username=%s errors=%s",
            self.request.POST.get("username", ""),
            list(form.errors.keys()),
        )
        return super().form_invalid(form)


class TeacherLoginView(LoginView):
    """
    教师登录入口
    """

    template_name = "accounts/teacher_login.html"

    def get_success_url(self):
        return reverse_lazy("teacher_dashboard")

    def form_valid(self, form):
        """
        限制只有“教师”角色的账户才能从教师入口登录。
        """
        user = form.get_user()
        profile = getattr(user, "profile", None)
        if not profile or profile.role != UserProfile.Role.TEACHER:
            logger.error(
                "teacher_login_role_mismatch user=%s actual_role=%s",
                user.username, getattr(profile, "role", None),
            )
            form.add_error(
                None,
                "该账号不是教师账号，请使用学生登录入口或联系管理员。",
            )
            return self.form_invalid(form)
        login(self.request, user)
        logger.info("teacher_login_success user=%s", user.username)
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        logger.warning(
            "teacher_login_failed username=%s errors=%s",
            self.request.POST.get("username", ""),
            list(form.errors.keys()),
        )
        return super().form_invalid(form)


@student_required
def student_dashboard(request):
    student = request.user
    logger.debug("student_dashboard_view user=%s", student.username)
    # 每次进入学生首页时，自动检查即将到期/开始的作业和考试并生成通知
    _create_deadline_notifications_for_student(student)

    enrolled_courses = Enrollment.objects.filter(student=student).count()
    completed_lessons = LessonProgress.objects.filter(student=student).count()
    favorite_courses = student.favorite_courses.count()

    # 最近在学 / 收藏课程
    recent_enrolled_courses = (
        Course.objects.filter(enrollments__student=student)
        .select_related("teacher")
        .order_by("-created_at")
        .distinct()[:3]
    )
    recent_favorite_courses = (
        Course.objects.filter(favorites__student=student)
        .select_related("teacher")
        .order_by("-favorites__created_at")
        .distinct()[:3]
    )

    unread_notifications = Notification.objects.filter(
        user=student, is_read=False
    ).count()
    recent_notifications = Notification.objects.filter(user=student).order_by(
        "-created_at"
    )[:5]

    # 最近7天学习活动统计（用于图表）
    now = timezone.now()
    chart_labels = []
    chart_data = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        chart_labels.append(day.strftime("%m-%d"))
        count = LessonProgress.objects.filter(
            student=student, completed_at__date=day
        ).count()
        chart_data.append(count)

    certificates_count = student.certificates.count() if hasattr(student, 'certificates') else 0

    return render(
        request,
        "accounts/student_dashboard.html",
        {
            "enrolled_courses": enrolled_courses,
            "completed_lessons": completed_lessons,
            "favorite_courses": favorite_courses,
            "recent_enrolled_courses": recent_enrolled_courses,
            "recent_favorite_courses": recent_favorite_courses,
            "unread_notifications": unread_notifications,
            "recent_notifications": recent_notifications,
            "chart_labels": json.dumps(chart_labels),
            "chart_data": json.dumps(chart_data),
            "certificates_count": certificates_count,
        },
    )


@teacher_required
def teacher_dashboard(request):
    teacher = request.user
    logger.debug("teacher_dashboard_view user=%s", teacher.username)
    courses_qs = Course.objects.filter(teacher=teacher)
    courses_count = courses_qs.count()
    students_count = (
        Enrollment.objects.filter(course__teacher=teacher)
        .values("student")
        .distinct()
        .count()
    )
    pending_assignments_qs = AssignmentSubmission.objects.filter(
        assignment__course__teacher=teacher, grade__isnull=True
    )
    pending_exams_qs = ExamSubmission.objects.filter(
        exam__course__teacher=teacher, score__isnull=True
    )

    pending_assignments = pending_assignments_qs.count()
    pending_exams = pending_exams_qs.count()

    # 最近课程与待处理事项
    recent_courses = (
        Course.objects.filter(teacher=teacher).order_by("-created_at")[:3]
    )
    recent_pending_assignments = (
        pending_assignments_qs.select_related("assignment", "student")
        .order_by("-submitted_at")[:3]
    )
    recent_pending_exams = (
        pending_exams_qs.select_related("exam", "student")
        .order_by("-submitted_at")[:3]
    )
    unread_notifications = Notification.objects.filter(
        user=teacher, is_read=False
    ).count()

    # 该教师整体的课程评分情况
    rating_stats = CourseReview.objects.filter(course__teacher=teacher).aggregate(
        avg=Avg("rating")
    )
    avg_course_rating = rating_stats["avg"]
    best_course = (
        courses_qs.annotate(avg_rating=Avg("reviews__rating"))
        .order_by("-avg_rating")
        .first()
    )

    # 课程选课人数分布（用于图表）
    course_names = []
    course_enrollment_counts = []
    for c in courses_qs.annotate(enroll_count=Count("enrollments"))[:10]:
        course_names.append(c.title[:15])
        course_enrollment_counts.append(c.enroll_count)

    return render(
        request,
        "accounts/teacher_dashboard.html",
        {
            "courses_count": courses_count,
            "students_count": students_count,
            "pending_assignments": pending_assignments,
            "pending_exams": pending_exams,
            "recent_courses": recent_courses,
            "recent_pending_assignments": recent_pending_assignments,
            "recent_pending_exams": recent_pending_exams,
            "unread_notifications": unread_notifications,
            "avg_course_rating": avg_course_rating,
            "best_course": best_course,
            "chart_course_names": json.dumps(course_names, ensure_ascii=False),
            "chart_enrollment_counts": json.dumps(course_enrollment_counts),
        },
    )


def user_logout(request):
    username = getattr(request.user, "username", "anonymous")
    logout(request)
    logger.info("user_logout user=%s", username)
    return redirect("/")


def signup(request):
    """
    通用注册入口：可选择注册为学生或教师
    """
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            profile = getattr(user, "profile", None)
            role = getattr(profile, "role", "student")
            logger.info(
                "user_signup_success user=%s role=%s",
                user.username, role,
            )
            if profile and profile.role == profile.Role.TEACHER:
                return redirect("teacher_dashboard")
            return redirect("student_dashboard")
        else:
            logger.warning(
                "user_signup_invalid username=%s errors=%s",
                request.POST.get("username", ""),
                list(form.errors.keys()),
            )
    else:
        form = SignupForm()

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def notifications(request):
    if request.method == "POST" and request.POST.get("action") == "mark_all_read":
        marked = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True
        )
        logger.info(
            "notifications_mark_all_read user=%s marked_count=%s",
            request.user.username,
            marked,
        )
        if marked:
            messages.success(request, f"已将 {marked} 条通知标记为已读。")
        else:
            messages.info(request, "当前没有未读通知。")
        return redirect("notifications")

    qs = Notification.objects.filter(user=request.user).order_by("-created_at")
    filter_type = request.GET.get("type", "all")
    logger.info(
        "notifications_view user=%s filter_type=%s",
        request.user.username,
        filter_type,
    )
    if filter_type == "assignment":
        qs = qs.filter(title__icontains="作业")
    elif filter_type == "exam":
        qs = qs.filter(title__icontains="考试")
    elif filter_type == "system":
        qs = qs.exclude(title__icontains="作业").exclude(title__icontains="考试")

    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "accounts/notifications.html",
        {
            "notifications": page_obj.object_list,
            "page_obj": page_obj,
            "filter_type": filter_type,
        },
    )


@login_required
def account_settings(request):
    """
    账户设置：学生和教师共用，修改基础账号信息和个人资料。
    """

    user = request.user
    profile = getattr(user, "profile", None)
    if request.method == "POST":
        form = AccountForm(request.POST, instance=user)
        profile_form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid() and profile_form.is_valid():
            form.save()
            profile_form.save()
            logger.info("account_settings_updated user=%s", user.username)
            messages.success(request, "账户信息已更新。")
            return redirect("account_settings")
        else:
            logger.warning(
                "account_settings_invalid user=%s account_errors=%s profile_errors=%s",
                user.username,
                list(form.errors.keys()),
                list(profile_form.errors.keys()),
            )
    else:
        form = AccountForm(instance=user)
        profile_form = ProfileForm(instance=profile)

    return render(
        request,
        "accounts/account_settings.html",
        {
            "form": form,
            "profile_form": profile_form,
        },
    )


@login_required
def learning_history(request):
    """
    学习记录：展示学生的课时完成、作业提交和考试提交历史。
    """

    student = request.user
    history_type = request.GET.get("kind", "all")
    start_date = request.GET.get("start", "").strip()
    end_date = request.GET.get("end", "").strip()
    logger.debug(
        "learning_history_view user=%s kind=%s start=%s end=%s",
        student.username, history_type, start_date, end_date,
    )

    lesson_qs = (
        LessonProgress.objects.filter(student=student)
        .select_related("lesson__course")
        .order_by("-completed_at")
    )
    assignment_qs = (
        AssignmentSubmission.objects.filter(student=student)
        .select_related("assignment__course")
        .order_by("-submitted_at")
    )
    exam_qs = (
        ExamSubmission.objects.filter(student=student)
        .select_related("exam__course")
        .order_by("-submitted_at")
    )

    if start_date:
        lesson_qs = lesson_qs.filter(completed_at__date__gte=start_date)
        assignment_qs = assignment_qs.filter(submitted_at__date__gte=start_date)
        exam_qs = exam_qs.filter(submitted_at__date__gte=start_date)
    if end_date:
        lesson_qs = lesson_qs.filter(completed_at__date__lte=end_date)
        assignment_qs = assignment_qs.filter(submitted_at__date__lte=end_date)
        exam_qs = exam_qs.filter(submitted_at__date__lte=end_date)

    lesson_history = lesson_qs[:50] if history_type in ("all", "lesson") else []
    assignment_history = (
        assignment_qs[:50] if history_type in ("all", "assignment") else []
    )
    exam_history = exam_qs[:50] if history_type in ("all", "exam") else []

    return render(
        request,
        "accounts/learning_history.html",
        {
            "lesson_history": lesson_history,
            "assignment_history": assignment_history,
            "exam_history": exam_history,
            "history_type": history_type,
            "start_date": start_date,
            "end_date": end_date,
        },
    )


@login_required
def learning_history_export_csv(request):
    """
    导出当前学生的学习记录为 CSV：
    - 已完成课时
    - 作业提交
    - 考试提交
    """

    student = request.user
    history_type = request.GET.get("kind", "all")
    start_date = request.GET.get("start", "").strip()
    end_date = request.GET.get("end", "").strip()
    logger.debug(
        "learning_history_csv_request user=%s kind=%s start=%s end=%s",
        student.username, history_type, start_date, end_date,
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response[
        "Content-Disposition"
    ] = f'attachment; filename="learning_history_{student.username}.csv"'

    writer = csv.writer(response)

    # 课时完成记录
    writer.writerow(["类型", "课程", "名称/标题", "时间"])
    lesson_qs = (
        LessonProgress.objects.filter(student=student)
        .select_related("lesson__course")
        .order_by("-completed_at")
    )
    assignment_qs = (
        AssignmentSubmission.objects.filter(student=student)
        .select_related("assignment__course")
        .order_by("-submitted_at")
    )
    exam_qs = (
        ExamSubmission.objects.filter(student=student)
        .select_related("exam__course")
        .order_by("-submitted_at")
    )
    if start_date:
        lesson_qs = lesson_qs.filter(completed_at__date__gte=start_date)
        assignment_qs = assignment_qs.filter(submitted_at__date__gte=start_date)
        exam_qs = exam_qs.filter(submitted_at__date__gte=start_date)
    if end_date:
        lesson_qs = lesson_qs.filter(completed_at__date__lte=end_date)
        assignment_qs = assignment_qs.filter(submitted_at__date__lte=end_date)
        exam_qs = exam_qs.filter(submitted_at__date__lte=end_date)

    rows_written = 0
    if history_type in ("all", "lesson"):
        for lp in lesson_qs:
            writer.writerow(
                [
                    "课时完成",
                    lp.lesson.course.title,
                    lp.lesson.title,
                    lp.completed_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
            rows_written += 1

    # 作业提交
    if history_type in ("all", "assignment"):
        for sub in assignment_qs:
            writer.writerow(
                [
                    "作业提交",
                    sub.assignment.course.title,
                    sub.assignment.title,
                    sub.submitted_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
            rows_written += 1

    # 考试提交
    if history_type in ("all", "exam"):
        for sub in exam_qs:
            writer.writerow(
                [
                    "考试提交",
                    sub.exam.course.title,
                    sub.exam.title,
                    sub.submitted_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
            rows_written += 1

    logger.info(
        "learning_history_csv_exported user=%s kind=%s rows=%s",
        student.username, history_type, rows_written,
    )
    return response


