import csv
import hashlib
import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Avg, Q, Count, Sum
from django.http import HttpRequest, HttpResponse, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import cache_page

from django.contrib.auth import get_user_model

from accounts.models import Notification
from accounts.utils import student_required, teacher_required
from .forms import (
    AnnouncementForm,
    AssignmentForm,
    AssignmentGradeForm,
    AssignmentSubmissionForm,
    CheckInForm,
    CourseEventForm,
    CourseForm,
    CourseOutlineForm,
    CourseQAForm,
    CourseResourceForm,
    CourseReviewForm,
    DiscussionForm,
    ExamForm,
    ExamGradeForm,
    ExamSubmissionForm,
    GroupTaskForm,
    GroupTaskGradeForm,
    GroupTaskSubmissionForm,
    LessonForm,
    LessonNoteForm,
    MessageForm,
    PollForm,
    PollOptionForm,
    QAAnswerForm,
    QuizForm,
    QuizQuestionForm,
    StudyGroupForm,
    StudyPlanForm,
)
from .models import (
    Achievement,
    Announcement,
    Assignment,
    AssignmentSubmission,
    Certificate,
    CheckIn,
    CheckInRecord,
    Course,
    CourseEvent,
    CourseFavorite,
    CourseQA,
    CourseResource,
    CourseReview,
    Discussion,
    Enrollment,
    Exam,
    ExamSubmission,
    GroupTask,
    GroupTaskSubmission,
    Lesson,
    LessonNote,
    LessonProgress,
    Message,
    Poll,
    PollOption,
    PollVote,
    QAAnswer,
    Quiz,
    QuizAnswerRecord,
    QuizAttempt,
    QuizQuestion,
    CourseOutline,
    StudyDuration,
    StudyGroup,
    StudyPlan,
    TaskPoint,
    TaskPointCompletion,
    UserAchievement,
    VideoProgress,
)

User = get_user_model()

logger = logging.getLogger(__name__)


def home(request: HttpRequest) -> HttpResponse:
    """
    平台首页：展示热门课程、平台统计和推荐内容。
    """

    logger.debug(
        "home_view authenticated=%s user=%s",
        request.user.is_authenticated,
        getattr(request.user, "username", "anonymous"),
    )
    unread_notifications = 0
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()

    cache_key = "home_popular_courses"
    popular_courses = cache.get(cache_key)
    if popular_courses is None:
        logger.debug("home_popular_cache_miss key=%s", cache_key)
        popular_courses = list(
            Course.objects.filter(is_published=True)
            .annotate(
                enroll_count=Count("enrollments"),
                avg_rating=Avg("reviews__rating"),
            )
            .select_related("teacher")
            .order_by("-enroll_count")[:6]
        )
        cache.set(cache_key, popular_courses, 300)
    else:
        logger.debug("home_popular_cache_hit key=%s", cache_key)
    latest_courses = Course.objects.filter(is_published=True).select_related("teacher")[:6]

    total_courses = Course.objects.filter(is_published=True).count()
    total_students = User.objects.filter(profile__role="student").count()
    total_teachers = User.objects.filter(profile__role="teacher").count()
    total_lessons = Lesson.objects.count()

    return render(
        request,
        "home.html",
        {
            "unread_notifications": unread_notifications,
            "popular_courses": popular_courses,
            "latest_courses": latest_courses,
            "total_courses": total_courses,
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_lessons": total_lessons,
        },
    )


# ---------------- 教师端视图 ----------------


@teacher_required
def teacher_course_list(request):
    courses_qs = Course.objects.filter(teacher=request.user).order_by("-created_at")
    logger.debug(
        "teacher_course_list_view user=%s count=%s",
        request.user.username, courses_qs.count(),
    )

    paginator = Paginator(courses_qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "courses/teacher_course_list.html",
        {
            "courses": page_obj.object_list,
            "page_obj": page_obj,
        },
    )


@teacher_required
def teacher_course_create(request):
    if request.method == "POST":
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user
            course.save()
            logger.info(
                "course_created user=%s course_id=%s title=%s",
                request.user.username, course.id, course.title,
            )
            return redirect("teacher_course_list")
        else:
            logger.error(
                "course_create_invalid user=%s errors=%s",
                request.user.username, list(form.errors.keys()),
            )
    else:
        form = CourseForm()
        logger.debug("course_create_form user=%s", request.user.username)
    return render(
        request,
        "courses/teacher_course_form.html",
        {
            "form": form,
            "page_title": "创建课程",
        },
    )


@teacher_required
def teacher_course_edit(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            logger.info(
                "course_updated user=%s course_id=%s",
                request.user.username, course_id,
            )
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "course_edit_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CourseForm(instance=course)
        logger.debug(
            "course_edit_form user=%s course_id=%s",
            request.user.username, course_id,
        )
    return render(
        request,
        "courses/teacher_course_form.html",
        {
            "form": form,
            "page_title": "编辑课程",
        },
    )


@teacher_required
def teacher_lesson_add(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = LessonForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.course = course
            lesson.save()
            logger.info(
                "lesson_created user=%s course_id=%s lesson_id=%s",
                request.user.username, course_id, lesson.id,
            )
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "lesson_add_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = LessonForm()
        logger.debug(
            "lesson_add_form user=%s course_id=%s",
            request.user.username, course_id,
        )
    return render(
        request,
        "courses/teacher_lesson_form.html",
        {
            "form": form,
            "course": course,
            "page_title": "添加课时",
            "submit_label": "保存课时",
        },
    )


@teacher_required
def teacher_lesson_edit(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id, course__teacher=request.user)
    if request.method == "POST":
        form = LessonForm(request.POST, request.FILES, instance=lesson)
        if form.is_valid():
            form.save()
            logger.info(
                "lesson_updated user=%s lesson_id=%s",
                request.user.username, lesson_id,
            )
            return redirect("teacher_course_detail", course_id=lesson.course.id)
        else:
            logger.error(
                "lesson_edit_invalid user=%s lesson_id=%s errors=%s",
                request.user.username, lesson_id, list(form.errors.keys()),
            )
    else:
        form = LessonForm(instance=lesson)
    return render(
        request,
        "courses/teacher_lesson_form.html",
        {
            "form": form,
            "course": lesson.course,
            "page_title": "编辑课时",
            "submit_label": "保存修改",
        },
    )


@teacher_required
def teacher_lesson_delete(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id, course__teacher=request.user)
    course_id = lesson.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_lesson_delete user=%s lesson_id=%s method=%s",
            request.user.username,
            lesson_id,
            request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    lesson.delete()
    logger.info(
        "lesson_deleted user=%s lesson_id=%s course_id=%s",
        request.user.username,
        lesson_id,
        course_id,
    )
    messages.success(request, "课时已删除。")
    return redirect("teacher_course_detail", course_id=course_id)


@teacher_required
def teacher_course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    lessons = course.lessons.all()
    assignments = course.assignments.all()
    exams = course.exams.all()
    enrollments = course.enrollments.select_related("student")
    announcements = course.announcements.all()[:5]
    avg_rating = course.reviews.aggregate(avg=Avg("rating"))["avg"]
    reviews_count = course.reviews.count()
    lesson_count = lessons.count()
    enrollment_count = enrollments.count()

    completed_students = 0
    if lesson_count:
        for enroll in enrollments:
            done = LessonProgress.objects.filter(
                student=enroll.student, lesson__course=course
            ).count()
            if done >= lesson_count:
                completed_students += 1
    completion_rate = int(completed_students / enrollment_count * 100) if enrollment_count else 0

    assignment_submission_total = AssignmentSubmission.objects.filter(
        assignment__course=course
    ).count()
    exam_submission_total = ExamSubmission.objects.filter(exam__course=course).count()
    pending_grading_total = AssignmentSubmission.objects.filter(
        assignment__course=course, grade__isnull=True
    ).count() + ExamSubmission.objects.filter(
        exam__course=course, score__isnull=True
    ).count()
    unanswered_questions = CourseQA.objects.filter(course=course, is_resolved=False).count()
    quizzes = course.quizzes.all()
    resources = course.resources.all()
    polls = course.polls.all()
    checkins = course.checkins.all()[:10]
    return render(
        request,
        "courses/teacher_course_detail.html",
        {
            "course": course,
            "lessons": lessons,
            "assignments": assignments,
            "exams": exams,
            "enrollments": enrollments,
            "announcements": announcements,
            "avg_rating": avg_rating,
            "reviews_count": reviews_count,
            "lesson_count": lesson_count,
            "enrollment_count": enrollment_count,
            "completion_rate": completion_rate,
            "assignment_submission_total": assignment_submission_total,
            "exam_submission_total": exam_submission_total,
            "pending_grading_total": pending_grading_total,
            "unanswered_questions": unanswered_questions,
            "quizzes": quizzes,
            "resources": resources,
            "polls": polls,
            "checkins": checkins,
        },
    )


@teacher_required
def teacher_assignment_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = AssignmentForm(request.POST, request.FILES)
        if form.is_valid():
            assignment = form.save(commit=False)
            assignment.course = course
            assignment.save()
            logger.info(
                "assignment_created user=%s course_id=%s assignment_id=%s",
                request.user.username, course_id, assignment.id,
            )

            # 为已选课学生创建通知
            notify_count = 0
            for enroll in Enrollment.objects.filter(course=course).select_related(
                "student"
            ):
                Notification.objects.create(
                    user=enroll.student,
                    title=f"新作业：{assignment.title}",
                    message=f"课程《{course.title}》发布了新作业。",
                    link=reverse("course_detail", args=[course.id]),
                )
                notify_count += 1
            logger.debug(
                "assignment_notify_dispatched assignment_id=%s targets=%s",
                assignment.id, notify_count,
            )

            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "assignment_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = AssignmentForm()
        logger.debug(
            "assignment_create_form user=%s course_id=%s",
            request.user.username, course_id,
        )
    return render(
        request,
        "courses/teacher_assignment_form.html",
        {
            "form": form,
            "course": course,
            "page_title": "发布作业",
            "submit_label": "发布作业",
        },
    )


@teacher_required
def teacher_assignment_edit(request, assignment_id):
    assignment = get_object_or_404(
        Assignment, id=assignment_id, course__teacher=request.user
    )
    if request.method == "POST":
        form = AssignmentForm(request.POST, request.FILES, instance=assignment)
        if form.is_valid():
            form.save()
            logger.info(
                "assignment_updated user=%s assignment_id=%s",
                request.user.username, assignment_id,
            )
            return redirect("teacher_course_detail", course_id=assignment.course.id)
        else:
            logger.error(
                "assignment_edit_invalid user=%s assignment_id=%s errors=%s",
                request.user.username, assignment_id, list(form.errors.keys()),
            )
    else:
        form = AssignmentForm(instance=assignment)
    return render(
        request,
        "courses/teacher_assignment_form.html",
        {
            "form": form,
            "course": assignment.course,
            "page_title": "编辑作业",
            "submit_label": "保存修改",
        },
    )


@teacher_required
def teacher_assignment_delete(request, assignment_id):
    assignment = get_object_or_404(
        Assignment, id=assignment_id, course__teacher=request.user
    )
    course_id = assignment.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_assignment_delete user=%s assignment_id=%s method=%s",
            request.user.username,
            assignment_id,
            request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    assignment.delete()
    logger.info(
        "assignment_deleted user=%s assignment_id=%s course_id=%s",
        request.user.username,
        assignment_id,
        course_id,
    )
    messages.success(request, "作业已删除。")
    return redirect("teacher_course_detail", course_id=course_id)


@teacher_required
def teacher_exam_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = ExamForm(request.POST, request.FILES)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.course = course
            exam.save()
            logger.info(
                "exam_created user=%s course_id=%s exam_id=%s",
                request.user.username, course_id, exam.id,
            )

            # 为已选课学生创建考试通知
            notify_count = 0
            for enroll in Enrollment.objects.filter(course=course).select_related(
                "student"
            ):
                Notification.objects.create(
                    user=enroll.student,
                    title=f"新考试：{exam.title}",
                    message=f"课程《{course.title}》发布了新的考试。",
                    link=reverse("course_detail", args=[course.id]),
                )
                notify_count += 1
            logger.debug(
                "exam_notify_dispatched exam_id=%s targets=%s",
                exam.id, notify_count,
            )

            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "exam_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = ExamForm()
        logger.debug(
            "exam_create_form user=%s course_id=%s",
            request.user.username, course_id,
        )
    return render(
        request,
        "courses/teacher_exam_form.html",
        {
            "form": form,
            "course": course,
            "page_title": "发布考试",
            "submit_label": "发布考试",
        },
    )


@teacher_required
def teacher_exam_edit(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, course__teacher=request.user)
    if request.method == "POST":
        form = ExamForm(request.POST, request.FILES, instance=exam)
        if form.is_valid():
            form.save()
            logger.info(
                "exam_updated user=%s exam_id=%s",
                request.user.username, exam_id,
            )
            return redirect("teacher_course_detail", course_id=exam.course.id)
        else:
            logger.error(
                "exam_edit_invalid user=%s exam_id=%s errors=%s",
                request.user.username, exam_id, list(form.errors.keys()),
            )
    else:
        form = ExamForm(instance=exam)
    return render(
        request,
        "courses/teacher_exam_form.html",
        {
            "form": form,
            "course": exam.course,
            "page_title": "编辑考试",
            "submit_label": "保存修改",
        },
    )


@teacher_required
def teacher_exam_delete(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, course__teacher=request.user)
    course_id = exam.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_exam_delete user=%s exam_id=%s method=%s",
            request.user.username,
            exam_id,
            request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    exam.delete()
    logger.info(
        "exam_deleted user=%s exam_id=%s course_id=%s",
        request.user.username,
        exam_id,
        course_id,
    )
    messages.success(request, "考试已删除。")
    return redirect("teacher_course_detail", course_id=course_id)


@teacher_required
def teacher_export_grades(request, course_id):
    """
    导出某门课程的成绩概览为 CSV
    列：用户名、作业提交数、作业平均成绩、考试提交数、考试平均分
    """

    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    enrollments = course.enrollments.select_related("student")
    logger.debug(
        "teacher_export_grades_start user=%s course_id=%s students=%s",
        request.user.username, course_id, enrollments.count(),
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response[
        "Content-Disposition"
    ] = f'attachment; filename="grades_course_{course.id}.csv"'

    writer = csv.writer(response)
    writer.writerow(
        ["用户名", "作业提交数", "作业平均成绩", "考试提交数", "考试平均分"]
    )

    for enroll in enrollments:
        student = enroll.student
        a_qs = AssignmentSubmission.objects.filter(
            assignment__course=course, student=student
        )
        e_qs = ExamSubmission.objects.filter(
            exam__course=course, student=student
        )

        a_count = a_qs.count()
        a_avg = a_qs.aggregate(avg=Avg("grade"))["avg"]
        e_count = e_qs.count()
        e_avg = e_qs.aggregate(avg=Avg("score"))["avg"]

        writer.writerow(
            [
                student.username,
                a_count,
                f"{a_avg:.2f}" if a_avg is not None else "",
                e_count,
                f"{e_avg:.2f}" if e_avg is not None else "",
            ]
        )

    logger.info(
        "teacher_grades_exported user=%s course_id=%s rows=%s",
        request.user.username, course_id, enrollments.count(),
    )
    return response


@teacher_required
def teacher_assignment_submissions(request, assignment_id):
    assignment = get_object_or_404(
        Assignment, id=assignment_id, course__teacher=request.user
    )
    status = request.GET.get("status", "all")
    sort = request.GET.get("sort", "newest")
    submissions = assignment.submissions.select_related("student")
    if status == "pending":
        submissions = submissions.filter(grade__isnull=True)
    elif status == "graded":
        submissions = submissions.filter(grade__isnull=False)
    if sort == "oldest":
        submissions = submissions.order_by("submitted_at")
    else:
        submissions = submissions.order_by("-submitted_at")

    total_count = assignment.submissions.count()
    pending_count = assignment.submissions.filter(grade__isnull=True).count()
    graded_count = assignment.submissions.filter(grade__isnull=False).count()
    return render(
        request,
        "courses/teacher_assignment_submissions.html",
        {
            "assignment": assignment,
            "submissions": submissions,
            "current_status": status,
            "current_sort": sort,
            "total_count": total_count,
            "pending_count": pending_count,
            "graded_count": graded_count,
        },
    )


@teacher_required
def teacher_grade_assignment(request, submission_id):
    submission = get_object_or_404(
        AssignmentSubmission,
        id=submission_id,
        assignment__course__teacher=request.user,
    )
    if request.method == "POST":
        form = AssignmentGradeForm(request.POST, instance=submission)
        if form.is_valid():
            form.save()
            logger.info(
                "assignment_graded user=%s submission_id=%s student=%s grade=%s",
                request.user.username, submission_id,
                submission.student.username, submission.grade,
            )
            return redirect(
                "teacher_assignment_submissions",
                assignment_id=submission.assignment.id,
            )
        else:
            logger.error(
                "assignment_grade_invalid user=%s submission_id=%s errors=%s",
                request.user.username, submission_id, list(form.errors.keys()),
            )
    else:
        form = AssignmentGradeForm(instance=submission)
        logger.debug(
            "assignment_grade_view user=%s submission_id=%s",
            request.user.username, submission_id,
        )
    return render(
        request,
        "courses/teacher_assignment_grade.html",
        {"submission": submission, "form": form},
    )


@teacher_required
def teacher_exam_submissions(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id, course__teacher=request.user)
    status = request.GET.get("status", "all")
    sort = request.GET.get("sort", "newest")
    submissions = exam.submissions.select_related("student")
    if status == "pending":
        submissions = submissions.filter(score__isnull=True)
    elif status == "graded":
        submissions = submissions.filter(score__isnull=False)
    if sort == "oldest":
        submissions = submissions.order_by("submitted_at")
    else:
        submissions = submissions.order_by("-submitted_at")

    total_count = exam.submissions.count()
    pending_count = exam.submissions.filter(score__isnull=True).count()
    graded_count = exam.submissions.filter(score__isnull=False).count()
    return render(
        request,
        "courses/teacher_exam_submissions.html",
        {
            "exam": exam,
            "submissions": submissions,
            "current_status": status,
            "current_sort": sort,
            "total_count": total_count,
            "pending_count": pending_count,
            "graded_count": graded_count,
        },
    )


@teacher_required
def teacher_grade_exam(request, submission_id):
    submission = get_object_or_404(
        ExamSubmission,
        id=submission_id,
        exam__course__teacher=request.user,
    )
    if request.method == "POST":
        form = ExamGradeForm(request.POST, instance=submission)
        if form.is_valid():
            form.save()
            logger.info(
                "exam_graded user=%s submission_id=%s student=%s score=%s",
                request.user.username, submission_id,
                submission.student.username, submission.score,
            )
            return redirect(
                "teacher_exam_submissions",
                exam_id=submission.exam.id,
            )
        else:
            logger.error(
                "exam_grade_invalid user=%s submission_id=%s errors=%s",
                request.user.username, submission_id, list(form.errors.keys()),
            )
    else:
        form = ExamGradeForm(instance=submission)
        logger.debug(
            "exam_grade_view user=%s submission_id=%s",
            request.user.username, submission_id,
        )
    return render(
        request,
        "courses/teacher_exam_grade.html",
        {"submission": submission, "form": form},
    )


# ---------------- 学生端视图 ----------------


@login_required
def course_list(request):
    courses_qs = Course.objects.filter(is_published=True).select_related("teacher")

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    level = request.GET.get("level", "").strip()
    price_filter = request.GET.get("price", "").strip()
    only_enrolled = request.GET.get("only_enrolled") == "1"
    only_favorite = request.GET.get("only_favorite") == "1"
    sort = request.GET.get("sort", "newest")
    logger.debug(
        "course_list_view user=%s q=%s category=%s level=%s price=%s sort=%s "
        "only_enrolled=%s only_favorite=%s",
        request.user.username, q, category, level, price_filter,
        sort, only_enrolled, only_favorite,
    )

    if q:
        courses_qs = courses_qs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(teacher__username__icontains=q)
            | Q(tags__icontains=q)
        )
    if category:
        courses_qs = courses_qs.filter(category__icontains=category)
    if level:
        courses_qs = courses_qs.filter(level=level)
    if price_filter == "free":
        courses_qs = courses_qs.filter(Q(price__isnull=True) | Q(price=0))
    elif price_filter == "paid":
        courses_qs = courses_qs.filter(price__gt=0)

    courses_qs = courses_qs.annotate(
        avg_rating=Avg("reviews__rating"),
        enroll_count=Count("enrollments", distinct=True),
    )

    if sort == "oldest":
        courses_qs = courses_qs.order_by("created_at")
    elif sort == "title":
        courses_qs = courses_qs.order_by("title")
    elif sort == "rating":
        courses_qs = courses_qs.order_by("-avg_rating")
    elif sort == "popular":
        courses_qs = courses_qs.order_by("-enroll_count")
    else:
        courses_qs = courses_qs.order_by("-created_at")

    enrolled_ids = set(
        Enrollment.objects.filter(student=request.user).values_list(
            "course_id", flat=True
        )
    )
    favorite_ids = set(
        CourseFavorite.objects.filter(student=request.user).values_list(
            "course_id", flat=True
        )
    )

    courses = list(courses_qs)
    if only_enrolled:
        courses = [c for c in courses if c.id in enrolled_ids]
    if only_favorite:
        courses = [c for c in courses if c.id in favorite_ids]

    paginator = Paginator(courses, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # 用于筛选下拉的可选分类
    categories = (
        Course.objects.exclude(category="")
        .values_list("category", flat=True)
        .distinct()
    )

    levels = Course.Level.choices

    return render(
        request,
        "courses/course_list.html",
        {
            "courses": page_obj.object_list,
            "enrolled_ids": enrolled_ids,
            "favorite_ids": favorite_ids,
            "q": q,
            "current_category": category,
            "current_level": level,
            "current_price": price_filter,
            "categories": categories,
            "levels": levels,
            "page_obj": page_obj,
            "only_enrolled": only_enrolled,
            "only_favorite": only_favorite,
            "current_sort": sort,
        },
    )


@student_required
def my_courses(request):
    """
    学生端“我的课程”：仅展示已选课程，并附带学习进度。
    """

    student = request.user
    logger.debug("my_courses_view user=%s", student.username)
    courses_qs = (
        Course.objects.filter(enrollments__student=student)
        .select_related("teacher")
        .annotate(
            total_lessons=Count("lessons", distinct=True),
            completed_lessons=Count(
                "lessons",
                filter=Q(lessons__progresses__student=student),
                distinct=True,
            ),
        )
        .order_by("-created_at")
        .distinct()
    )
    courses = list(courses_qs)
    for course in courses:
        if course.total_lessons:
            course.progress_percent = int(
                (course.completed_lessons / course.total_lessons) * 100
            )
        else:
            course.progress_percent = 0
        completed_ids = set(
            LessonProgress.objects.filter(student=student, lesson__course=course).values_list(
                "lesson_id", flat=True
            )
        )
        course.next_lesson = None
        for lesson in course.lessons.all():
            if lesson.id not in completed_ids:
                course.next_lesson = lesson
                break

    favorite_ids = set(
        CourseFavorite.objects.filter(student=student).values_list(
            "course_id", flat=True
        )
    )

    return render(
        request,
        "courses/my_courses.html",
        {
            "courses": courses,
            "favorite_ids": favorite_ids,
        },
    )


@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    logger.debug(
        "course_detail_view user=%s course_id=%s",
        request.user.username, course_id,
    )
    lessons = course.lessons.all()
    assignments = list(course.assignments.all().prefetch_related("submissions"))
    exams = list(course.exams.all().prefetch_related("submissions"))
    enrolled = Enrollment.objects.filter(course=course, student=request.user).exists()
    completed_lesson_ids = set()
    completed_count = 0
    total_lessons = lessons.count()
    is_favorite = False
    user_review = None
    next_lesson = None
    now = timezone.now()
    if request.user.is_authenticated:
        completed_qs = LessonProgress.objects.filter(
            student=request.user, lesson__course=course
        ).values_list("lesson_id", flat=True)
        completed_lesson_ids = set(completed_qs)
        completed_count = len(completed_lesson_ids)
        is_favorite = CourseFavorite.objects.filter(
            student=request.user, course=course
        ).exists()
        if enrolled:
            user_review = CourseReview.objects.filter(
                course=course, student=request.user
            ).first()
    # 作业状态：用于前端展示“可提交/不可提交原因”
    for assignment in assignments:
        user_submission = None
        if request.user.is_authenticated:
            user_submission = next(
                (
                    sub
                    for sub in assignment.submissions.all()
                    if sub.student_id == request.user.id
                ),
                None,
            )
        assignment.user_submission = user_submission
        if not enrolled:
            assignment.can_submit = False
            assignment.submit_status = "需先选课"
        elif assignment.due_date and assignment.due_date < now:
            assignment.can_submit = False
            assignment.submit_status = "已截止"
        elif user_submission:
            assignment.can_submit = True
            assignment.submit_status = "可重新提交"
        else:
            assignment.can_submit = True
            assignment.submit_status = "可提交"

    # 考试状态：用于前端展示“可提交/不可提交原因”
    for exam in exams:
        user_submission = None
        if request.user.is_authenticated:
            user_submission = next(
                (sub for sub in exam.submissions.all() if sub.student_id == request.user.id),
                None,
            )
        exam.user_submission = user_submission
        if not enrolled:
            exam.can_submit = False
            exam.submit_status = "需先选课"
        elif exam.start_time and now < exam.start_time:
            exam.can_submit = False
            exam.submit_status = "未开始"
        elif exam.end_time and now > exam.end_time:
            exam.can_submit = False
            exam.submit_status = "已结束"
        elif user_submission:
            exam.can_submit = True
            exam.submit_status = "可重新提交"
        else:
            exam.can_submit = True
            exam.submit_status = "可提交"

    # 下一节推荐课时（用于“继续学习”按钮）
    if enrolled and total_lessons:
        for lesson in lessons:
            if lesson.id not in completed_lesson_ids:
                next_lesson = lesson
                break

    # 课程评分统计
    rating_stats = course.reviews.aggregate(avg=Avg("rating"))
    avg_rating = rating_stats["avg"]
    reviews_count = course.reviews.count()

    # 课程讨论
    discussions = course.discussions.filter(parent__isnull=True).select_related("author").prefetch_related("replies__author")
    discussion_form = DiscussionForm()
    review_form = CourseReviewForm(instance=user_review)

    # 课程公告
    announcements = course.announcements.all()[:5]
    # 课程问答
    recent_questions = course.questions.select_related("author").prefetch_related("answers")[:5]
    # 选课人数
    enrollment_count = course.enrollments.count()
    # 章节测验
    quizzes = course.quizzes.filter(is_published=True)
    # 课程资源
    resources = course.resources.all()
    # 投票/问卷
    polls = course.polls.filter(is_active=True)
    # 活跃签到
    active_checkins = course.checkins.filter(is_active=True)
    # 小组
    my_groups = []
    if enrolled:
        my_groups = StudyGroup.objects.filter(course=course, members=request.user)

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "discussion":
            discussion_form = DiscussionForm(request.POST)
            if discussion_form.is_valid() and enrolled:
                discussion = discussion_form.save(commit=False)
                discussion.course = course
                discussion.author = request.user
                parent_id = request.POST.get("parent_id")
                if parent_id:
                    discussion.parent_id = int(parent_id)
                discussion.save()
                return redirect("course_detail", course_id=course.id)
        elif form_type == "review" and enrolled:
            review_form = CourseReviewForm(request.POST, instance=user_review)
            if review_form.is_valid():
                review = review_form.save(commit=False)
                review.course = course
                review.student = request.user
                review.save()
                return redirect("course_detail", course_id=course.id)
    return render(
        request,
        "courses/course_detail.html",
        {
            "course": course,
            "lessons": lessons,
            "assignments": assignments,
            "exams": exams,
            "enrolled": enrolled,
            "completed_lesson_ids": completed_lesson_ids,
            "completed_count": completed_count,
            "total_lessons": total_lessons,
            "is_favorite": is_favorite,
            "next_lesson": next_lesson,
            "avg_rating": avg_rating,
            "reviews_count": reviews_count,
            "enrollment_count": enrollment_count,
            "user_review": user_review,
            "discussions": discussions,
            "discussion_form": discussion_form,
            "review_form": review_form,
            "announcements": announcements,
            "recent_questions": recent_questions,
            "quizzes": quizzes,
            "resources": resources,
            "polls": polls,
            "active_checkins": active_checkins,
            "my_groups": my_groups,
        },
    )


@student_required
def enroll_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    _, created = Enrollment.objects.get_or_create(course=course, student=request.user)
    if created:
        logger.info(
            "enroll_success user=%s course_id=%s",
            request.user.username, course.id,
        )
    else:
        logger.debug(
            "enroll_duplicate user=%s course_id=%s",
            request.user.username, course.id,
        )
    return redirect("course_detail", course_id=course.id)


@student_required
def assignment_submit(request, assignment_id):
    assignment = get_object_or_404(Assignment, id=assignment_id)
    logger.debug(
        "assignment_submit_view user=%s assignment_id=%s method=%s",
        request.user.username, assignment_id, request.method,
    )
    if not Enrollment.objects.filter(
        course=assignment.course, student=request.user
    ).exists():
        logger.warning(
            "assignment_submit_blocked_not_enrolled user=%s assignment_id=%s course_id=%s",
            request.user.username,
            assignment_id,
            assignment.course.id,
        )
        messages.error(request, "你尚未选修该课程，暂时不能提交作业。")
        return redirect("course_detail", course_id=assignment.course.id)
    now = timezone.now()
    if assignment.due_date and now > assignment.due_date:
        logger.warning(
            "assignment_submit_blocked_due_date user=%s assignment_id=%s due_date=%s now=%s",
            request.user.username,
            assignment_id,
            assignment.due_date,
            now,
        )
        messages.error(request, "该作业已超过截止时间，无法提交。")
        return redirect("course_detail", course_id=assignment.course.id)
    if request.method == "POST":
        form = AssignmentSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            defaults = {
                "answer_text": form.cleaned_data.get("answer_text", ""),
                "submitted_at": now,
            }
            uploaded_file = form.cleaned_data.get("file")
            if uploaded_file is not None:
                defaults["file"] = uploaded_file
            _, created = AssignmentSubmission.objects.update_or_create(
                assignment=assignment, student=request.user, defaults=defaults
            )
            if created:
                logger.info(
                    "assignment_submitted user=%s assignment_id=%s",
                    request.user.username,
                    assignment_id,
                )
                messages.success(request, "作业提交成功。")
            else:
                logger.info(
                    "assignment_resubmitted user=%s assignment_id=%s",
                    request.user.username,
                    assignment_id,
                )
                messages.success(request, "作业已更新为最新提交。")
            return redirect("course_detail", course_id=assignment.course.id)
        else:
            logger.error(
                "assignment_submit_form_invalid user=%s assignment_id=%s errors=%s",
                request.user.username,
                assignment_id,
                list(form.errors.keys()),
            )
    else:
        form = AssignmentSubmissionForm()
    return render(
        request,
        "courses/assignment_submit.html",
        {"form": form, "assignment": assignment},
    )


@student_required
def exam_submit(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    logger.debug(
        "exam_submit_view user=%s exam_id=%s method=%s",
        request.user.username, exam_id, request.method,
    )
    if not Enrollment.objects.filter(course=exam.course, student=request.user).exists():
        logger.warning(
            "exam_submit_blocked_not_enrolled user=%s exam_id=%s course_id=%s",
            request.user.username,
            exam_id,
            exam.course.id,
        )
        messages.error(request, "你尚未选修该课程，暂时不能提交考试。")
        return redirect("course_detail", course_id=exam.course.id)
    now = timezone.now()
    if exam.start_time and now < exam.start_time:
        logger.warning(
            "exam_submit_blocked_not_started user=%s exam_id=%s start_time=%s now=%s",
            request.user.username,
            exam_id,
            exam.start_time,
            now,
        )
        messages.error(request, "考试尚未开始，暂时不能提交。")
        return redirect("course_detail", course_id=exam.course.id)
    if exam.end_time and now > exam.end_time:
        logger.warning(
            "exam_submit_blocked_ended user=%s exam_id=%s end_time=%s now=%s",
            request.user.username,
            exam_id,
            exam.end_time,
            now,
        )
        messages.error(request, "考试已结束，无法提交。")
        return redirect("course_detail", course_id=exam.course.id)
    if request.method == "POST":
        form = ExamSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            defaults = {
                "answer_text": form.cleaned_data.get("answer_text", ""),
                "submitted_at": now,
            }
            uploaded_file = form.cleaned_data.get("file")
            if uploaded_file is not None:
                defaults["file"] = uploaded_file
            _, created = ExamSubmission.objects.update_or_create(
                exam=exam, student=request.user, defaults=defaults
            )
            if created:
                logger.info(
                    "exam_submitted user=%s exam_id=%s",
                    request.user.username,
                    exam_id,
                )
                messages.success(request, "考试答卷提交成功。")
            else:
                logger.info(
                    "exam_resubmitted user=%s exam_id=%s",
                    request.user.username,
                    exam_id,
                )
                messages.success(request, "考试答卷已更新为最新提交。")
            return redirect("course_detail", course_id=exam.course.id)
        else:
            logger.error(
                "exam_submit_form_invalid user=%s exam_id=%s errors=%s",
                request.user.username,
                exam_id,
                list(form.errors.keys()),
            )
    else:
        form = ExamSubmissionForm()
    return render(
        request,
        "courses/exam_submit.html",
        {"form": form, "exam": exam},
    )


@student_required
def lesson_mark_complete(request, lesson_id):
    """
    学生标记课时为已完成（学习进度）
    """

    lesson = get_object_or_404(Lesson, id=lesson_id)
    if not Enrollment.objects.filter(course=lesson.course, student=request.user).exists():
        logger.warning(
            "lesson_mark_complete_blocked_not_enrolled user=%s lesson_id=%s course_id=%s",
            request.user.username, lesson_id, lesson.course.id,
        )
        messages.error(request, "你尚未选修该课程，请先选课。")
        return redirect("course_detail", course_id=lesson.course.id)
    _, created = LessonProgress.objects.get_or_create(
        student=request.user, lesson=lesson
    )
    if created:
        logger.info(
            "lesson_marked_complete user=%s lesson_id=%s course_id=%s",
            request.user.username, lesson_id, lesson.course.id,
        )
    else:
        logger.debug(
            "lesson_already_complete user=%s lesson_id=%s",
            request.user.username, lesson_id,
        )
    lesson_tp = TaskPoint.objects.filter(lesson=lesson, point_type="lesson").first()
    if lesson_tp:
        TaskPointCompletion.objects.get_or_create(task_point=lesson_tp, student=request.user)
    _try_issue_certificate(request.user, lesson.course)
    _check_achievements(request.user)
    return redirect("course_detail", course_id=lesson.course.id)


def _try_issue_certificate(student, course):
    """如果学生已完成课程所有课时，则自动颁发证书。"""
    total = course.lessons.count()
    if total == 0:
        logger.debug(
            "certificate_skip_no_lessons student=%s course_id=%s",
            student.username, course.id,
        )
        return
    completed = LessonProgress.objects.filter(
        student=student, lesson__course=course
    ).count()
    logger.debug(
        "certificate_check student=%s course_id=%s completed=%s total=%s",
        student.username, course.id, completed, total,
    )
    if completed >= total and not Certificate.objects.filter(student=student, course=course).exists():
        raw = f"{student.id}-{course.id}-{timezone.now().isoformat()}"
        cert_id = hashlib.sha256(raw.encode()).hexdigest()[:16].upper()
        try:
            Certificate.objects.create(
                student=student, course=course, certificate_id=f"CERT-{cert_id}"
            )
        except Exception:
            logger.exception(
                "certificate_create_failed student=%s course_id=%s cert_id=%s",
                student.username, course.id, cert_id,
            )
            return
        Notification.objects.create(
            user=student,
            title=f"恭喜获得证书：{course.title}",
            message=f"你已完成课程《{course.title}》的所有课时，证书编号：CERT-{cert_id}。",
            link=reverse("my_certificates"),
        )
        logger.info(
            "certificate_issued student=%s course_id=%s cert_id=CERT-%s",
            student.username, course.id, cert_id,
        )


@student_required
def favorite_toggle(request, course_id):
    """
    学生收藏 / 取消收藏课程
    """

    course = get_object_or_404(Course, id=course_id)
    fav, created = CourseFavorite.objects.get_or_create(
        student=request.user, course=course
    )
    if not created:
        # 已存在则取消收藏
        fav.delete()
        logger.info(
            "favorite_removed user=%s course_id=%s",
            request.user.username, course.id,
        )
    else:
        logger.info(
            "favorite_added user=%s course_id=%s",
            request.user.username, course.id,
        )
    next_url = request.GET.get("next") or reverse("course_detail", args=[course.id])
    return redirect(next_url)


@student_required
def my_certificates(request):
    """学生的证书列表。"""
    logger.debug("my_certificates_view user=%s", request.user.username)
    certificates = Certificate.objects.filter(
        student=request.user
    ).select_related("course", "course__teacher")
    return render(request, "courses/my_certificates.html", {"certificates": certificates})


# ================== 课程公告 ==================


@teacher_required
def teacher_announcement_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.course = course
            ann.save()
            notify_count = 0
            for enroll in Enrollment.objects.filter(course=course).select_related("student"):
                Notification.objects.create(
                    user=enroll.student,
                    title=f"公告：{ann.title}",
                    message=f"课程《{course.title}》发布了新公告。",
                    link=reverse("course_detail", args=[course.id]),
                )
                notify_count += 1
            logger.info(
                "announcement_created user=%s course_id=%s announcement_id=%s notified=%s",
                request.user.username, course_id, ann.id, notify_count,
            )
            messages.success(request, "公告发布成功。")
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "announcement_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = AnnouncementForm()
        logger.debug(
            "announcement_create_form user=%s course_id=%s",
            request.user.username, course_id,
        )
    return render(request, "courses/teacher_announcement_form.html", {
        "form": form, "course": course, "page_title": "发布公告",
    })


@teacher_required
def teacher_announcement_edit(request, announcement_id):
    ann = get_object_or_404(Announcement, id=announcement_id, course__teacher=request.user)
    if request.method == "POST":
        form = AnnouncementForm(request.POST, instance=ann)
        if form.is_valid():
            form.save()
            logger.info(
                "announcement_updated user=%s announcement_id=%s",
                request.user.username, announcement_id,
            )
            messages.success(request, "公告已更新。")
            return redirect("teacher_course_detail", course_id=ann.course.id)
        else:
            logger.error(
                "announcement_edit_invalid user=%s announcement_id=%s errors=%s",
                request.user.username, announcement_id, list(form.errors.keys()),
            )
    else:
        form = AnnouncementForm(instance=ann)
    return render(request, "courses/teacher_announcement_form.html", {
        "form": form, "course": ann.course, "page_title": "编辑公告",
    })


@teacher_required
def teacher_announcement_delete(request, announcement_id):
    ann = get_object_or_404(Announcement, id=announcement_id, course__teacher=request.user)
    course_id = ann.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_announcement_delete user=%s announcement_id=%s method=%s",
            request.user.username, announcement_id, request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    ann.delete()
    logger.info(
        "announcement_deleted user=%s announcement_id=%s course_id=%s",
        request.user.username, announcement_id, course_id,
    )
    messages.success(request, "公告已删除。")
    return redirect("teacher_course_detail", course_id=course_id)


# ================== 学习笔记 ==================


@student_required
def lesson_notes(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    logger.debug(
        "lesson_notes_view user=%s lesson_id=%s method=%s",
        request.user.username, lesson_id, request.method,
    )
    if not Enrollment.objects.filter(course=lesson.course, student=request.user).exists():
        logger.warning(
            "lesson_notes_blocked_not_enrolled user=%s lesson_id=%s",
            request.user.username, lesson_id,
        )
        messages.error(request, "请先选课。")
        return redirect("course_detail", course_id=lesson.course.id)

    my_note = LessonNote.objects.filter(student=request.user, lesson=lesson).first()
    public_notes = LessonNote.objects.filter(lesson=lesson, is_public=True).exclude(
        student=request.user
    ).select_related("student")[:20]

    if request.method == "POST":
        form = LessonNoteForm(request.POST, instance=my_note)
        if form.is_valid():
            note = form.save(commit=False)
            note.student = request.user
            note.lesson = lesson
            note.save()
            logger.info(
                "lesson_note_saved user=%s lesson_id=%s note_id=%s is_public=%s",
                request.user.username, lesson_id, note.id, note.is_public,
            )
            messages.success(request, "笔记已保存。")
            return redirect("lesson_notes", lesson_id=lesson.id)
        else:
            logger.error(
                "lesson_note_form_invalid user=%s lesson_id=%s errors=%s",
                request.user.username, lesson_id, list(form.errors.keys()),
            )
    else:
        form = LessonNoteForm(instance=my_note)

    return render(request, "courses/lesson_notes.html", {
        "lesson": lesson, "form": form, "my_note": my_note,
        "public_notes": public_notes,
    })


@student_required
def my_notes(request):
    """所有笔记列表。"""
    logger.debug("my_notes_view user=%s", request.user.username)
    notes = LessonNote.objects.filter(student=request.user).select_related(
        "lesson__course"
    )
    return render(request, "courses/my_notes.html", {"notes": notes})


# ================== 学习计划 ==================


@student_required
def study_plans(request):
    logger.debug("study_plans_view user=%s", request.user.username)
    plans = StudyPlan.objects.filter(student=request.user)
    now = timezone.now().date()
    for plan in plans:
        total_days = (plan.end_date - plan.start_date).days or 1
        elapsed = min((now - plan.start_date).days, total_days)
        plan.progress_percent = int(max(0, elapsed / total_days * 100))
        plan.is_overdue = now > plan.end_date
        weeks_elapsed = max(1, elapsed // 7 + 1)
        plan.actual_lessons = LessonProgress.objects.filter(
            student=request.user,
            completed_at__date__gte=plan.start_date,
            completed_at__date__lte=min(now, plan.end_date),
        ).count()
        plan.target_lessons = plan.weekly_lessons * weeks_elapsed
    return render(request, "courses/study_plans.html", {"plans": plans})


@student_required
def study_plan_create(request):
    if request.method == "POST":
        form = StudyPlanForm(request.POST)
        if form.is_valid():
            plan = form.save(commit=False)
            plan.student = request.user
            plan.save()
            logger.info(
                "study_plan_created user=%s plan_id=%s title=%s",
                request.user.username, plan.id, plan.title,
            )
            messages.success(request, "学习计划已创建。")
            return redirect("study_plans")
        else:
            logger.error(
                "study_plan_create_invalid user=%s errors=%s",
                request.user.username, list(form.errors.keys()),
            )
    else:
        form = StudyPlanForm()
        logger.debug("study_plan_create_form user=%s", request.user.username)
    return render(request, "courses/study_plan_form.html", {
        "form": form, "page_title": "创建学习计划",
    })


@student_required
def study_plan_edit(request, plan_id):
    plan = get_object_or_404(StudyPlan, id=plan_id, student=request.user)
    logger.debug(
        "study_plan_edit_view user=%s plan_id=%s",
        request.user.username, plan_id,
    )
    if request.method == "POST":
        form = StudyPlanForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            logger.info(
                "study_plan_updated user=%s plan_id=%s",
                request.user.username, plan_id,
            )
            messages.success(request, "学习计划已更新。")
            return redirect("study_plans")
        else:
            logger.error(
                "study_plan_edit_invalid user=%s plan_id=%s errors=%s",
                request.user.username, plan_id, list(form.errors.keys()),
            )
    else:
        form = StudyPlanForm(instance=plan)
    return render(request, "courses/study_plan_form.html", {
        "form": form, "page_title": "编辑学习计划",
    })


@student_required
def study_plan_delete(request, plan_id):
    plan = get_object_or_404(StudyPlan, id=plan_id, student=request.user)
    if request.method != "POST":
        logger.warning(
            "invalid_method study_plan_delete user=%s plan_id=%s method=%s",
            request.user.username, plan_id, request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    plan.delete()
    logger.info(
        "study_plan_deleted user=%s plan_id=%s",
        request.user.username, plan_id,
    )
    messages.success(request, "学习计划已删除。")
    return redirect("study_plans")


# ================== 课程问答 ==================


@login_required
def course_qa_list(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    questions = course.questions.select_related("author").prefetch_related("answers")
    status_filter = request.GET.get("status", "all")
    logger.debug(
        "course_qa_list_view user=%s course_id=%s status=%s",
        request.user.username, course_id, status_filter,
    )
    if status_filter == "open":
        questions = questions.filter(is_resolved=False)
    elif status_filter == "resolved":
        questions = questions.filter(is_resolved=True)

    paginator = Paginator(questions, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "courses/course_qa_list.html", {
        "course": course, "questions": page_obj.object_list,
        "page_obj": page_obj, "status_filter": status_filter,
    })


@login_required
def course_qa_detail(request, question_id):
    question = get_object_or_404(CourseQA.objects.select_related("course", "author"), id=question_id)
    answers = question.answers.select_related("author")
    enrolled = Enrollment.objects.filter(course=question.course, student=request.user).exists()
    is_teacher = question.course.teacher == request.user
    logger.debug(
        "course_qa_detail_view user=%s question_id=%s enrolled=%s is_teacher=%s",
        request.user.username, question_id, enrolled, is_teacher,
    )

    if request.method == "POST":
        if not (enrolled or is_teacher):
            logger.warning(
                "qa_action_denied user=%s question_id=%s reason=not_enrolled_or_teacher",
                request.user.username, question_id,
            )
            messages.error(request, "需要选课或身份为教师才能回答问题。")
            return redirect("course_qa_detail", question_id=question.id)

        action = request.POST.get("action")
        if action == "answer":
            form = QAAnswerForm(request.POST)
            if form.is_valid():
                answer = form.save(commit=False)
                answer.question = question
                answer.author = request.user
                answer.save()
                logger.info(
                    "qa_answer_created user=%s question_id=%s answer_id=%s",
                    request.user.username, question_id, answer.id,
                )
                if request.user != question.author:
                    Notification.objects.create(
                        user=question.author,
                        title=f"你的问题收到了新回答",
                        message=f"问题《{question.title}》有新的回答。",
                        link=reverse("course_qa_detail", args=[question.id]),
                    )
                messages.success(request, "回答已提交。")
                return redirect("course_qa_detail", question_id=question.id)
            else:
                logger.error(
                    "qa_answer_form_invalid user=%s question_id=%s errors=%s",
                    request.user.username, question_id, list(form.errors.keys()),
                )
        elif action == "resolve" and (request.user == question.author or is_teacher):
            question.is_resolved = True
            question.save()
            logger.info(
                "qa_resolved user=%s question_id=%s",
                request.user.username, question_id,
            )
            messages.success(request, "问题已标记为已解决。")
            return redirect("course_qa_detail", question_id=question.id)
        elif action == "accept" and (request.user == question.author or is_teacher):
            answer_id = request.POST.get("answer_id")
            if answer_id:
                QAAnswer.objects.filter(question=question).update(is_accepted=False)
                QAAnswer.objects.filter(id=answer_id, question=question).update(is_accepted=True)
                question.is_resolved = True
                question.save()
                logger.info(
                    "qa_accepted user=%s question_id=%s answer_id=%s",
                    request.user.username, question_id, answer_id,
                )
                messages.success(request, "已采纳该回答。")
            return redirect("course_qa_detail", question_id=question.id)

    answer_form = QAAnswerForm()
    return render(request, "courses/course_qa_detail.html", {
        "question": question, "answers": answers, "answer_form": answer_form,
        "enrolled": enrolled, "is_teacher": is_teacher,
    })


@login_required
def course_qa_create(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrolled = Enrollment.objects.filter(course=course, student=request.user).exists()
    is_teacher = course.teacher == request.user
    if not (enrolled or is_teacher):
        logger.warning(
            "qa_create_blocked_not_enrolled user=%s course_id=%s",
            request.user.username, course_id,
        )
        messages.error(request, "需要选课后才能提问。")
        return redirect("course_detail", course_id=course.id)

    if request.method == "POST":
        form = CourseQAForm(request.POST)
        if form.is_valid():
            qa = form.save(commit=False)
            qa.course = course
            qa.author = request.user
            qa.save()
            logger.info(
                "qa_created user=%s course_id=%s question_id=%s",
                request.user.username, course_id, qa.id,
            )
            if not is_teacher:
                Notification.objects.create(
                    user=course.teacher,
                    title=f"新问题：{qa.title}",
                    message=f"课程《{course.title}》有新的学生提问。",
                    link=reverse("course_qa_detail", args=[qa.id]),
                )
            messages.success(request, "问题已发布。")
            return redirect("course_qa_detail", question_id=qa.id)
        else:
            logger.error(
                "qa_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CourseQAForm()
    return render(request, "courses/course_qa_form.html", {
        "form": form, "course": course, "page_title": "提问",
    })


# ================== 站内私信 ==================


@login_required
def inbox(request):
    received = Message.objects.filter(receiver=request.user).select_related("sender")
    sent = Message.objects.filter(sender=request.user).select_related("receiver")
    tab = request.GET.get("tab", "received")
    logger.debug(
        "inbox_view user=%s tab=%s",
        request.user.username, tab,
    )

    if tab == "sent":
        msg_list = sent
    else:
        msg_list = received

    paginator = Paginator(msg_list, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    unread_count = received.filter(is_read=False).count()
    return render(request, "courses/inbox.html", {
        "messages_list": page_obj.object_list, "page_obj": page_obj,
        "tab": tab, "unread_count": unread_count,
    })


@login_required
def message_detail(request, message_id):
    msg = get_object_or_404(Message, id=message_id)
    if msg.receiver != request.user and msg.sender != request.user:
        logger.error(
            "message_access_denied user=%s message_id=%s",
            request.user.username, message_id,
        )
        messages.error(request, "无权查看该消息。")
        return redirect("inbox")
    if msg.receiver == request.user and not msg.is_read:
        msg.is_read = True
        msg.save()
        logger.info(
            "message_marked_read user=%s message_id=%s",
            request.user.username, message_id,
        )
    return render(request, "courses/message_detail.html", {"msg": msg})


@login_required
def message_compose(request, receiver_id=None):
    receiver = None
    if receiver_id:
        receiver = get_object_or_404(User, id=receiver_id)

    if request.method == "POST":
        form = MessageForm(request.POST)
        receiver_username = request.POST.get("receiver_username", "").strip()
        if not receiver:
            receiver = User.objects.filter(username=receiver_username).first()
        if not receiver:
            logger.warning(
                "message_compose_unknown_receiver user=%s receiver_username=%s",
                request.user.username, receiver_username,
            )
            messages.error(request, "找不到该用户。")
        elif receiver == request.user:
            logger.warning(
                "message_compose_to_self user=%s",
                request.user.username,
            )
            messages.error(request, "不能给自己发消息。")
        elif form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            msg.receiver = receiver
            msg.save()
            Notification.objects.create(
                user=receiver,
                title=f"新私信：{msg.subject}",
                message=f"{request.user.username} 给你发了一条私信。",
                link=reverse("message_detail", args=[msg.id]),
            )
            logger.info(
                "message_sent sender=%s receiver=%s message_id=%s",
                request.user.username, receiver.username, msg.id,
            )
            messages.success(request, "消息已发送。")
            return redirect("inbox")
        else:
            logger.error(
                "message_compose_invalid user=%s errors=%s",
                request.user.username, list(form.errors.keys()),
            )
    else:
        form = MessageForm()
        logger.debug(
            "message_compose_view user=%s receiver_id=%s",
            request.user.username, receiver_id,
        )

    return render(request, "courses/message_compose.html", {
        "form": form, "receiver": receiver,
    })


# ================== 排行榜与成就 ==================


@login_required
def leaderboard(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    logger.debug(
        "leaderboard_view user=%s course_id=%s",
        request.user.username, course_id,
    )
    enrolled_students = User.objects.filter(enrollments__course=course).distinct()
    total_lessons = course.lessons.count()

    board = []
    for student in enrolled_students:
        completed = LessonProgress.objects.filter(
            student=student, lesson__course=course
        ).count()
        a_avg = AssignmentSubmission.objects.filter(
            assignment__course=course, student=student, grade__isnull=False
        ).aggregate(avg=Avg("grade"))["avg"] or 0
        e_avg = ExamSubmission.objects.filter(
            exam__course=course, student=student, score__isnull=False
        ).aggregate(avg=Avg("score"))["avg"] or 0
        progress = int(completed / total_lessons * 100) if total_lessons else 0
        board.append({
            "student": student,
            "completed": completed,
            "progress": progress,
            "assignment_avg": a_avg,
            "exam_avg": e_avg,
            "score": float(a_avg) + float(e_avg) + progress,
        })
    board.sort(key=lambda x: x["score"], reverse=True)
    for i, item in enumerate(board):
        item["rank"] = i + 1

    return render(request, "courses/leaderboard.html", {
        "course": course, "board": board,
    })


@login_required
def achievements_view(request):
    logger.debug("achievements_view user=%s", request.user.username)
    all_achievements = Achievement.objects.all()
    earned_ids = set(
        UserAchievement.objects.filter(user=request.user).values_list("achievement_id", flat=True)
    )
    for ach in all_achievements:
        ach.earned = ach.id in earned_ids
    return render(request, "courses/achievements.html", {
        "achievements": all_achievements, "earned_count": len(earned_ids),
    })


def _check_achievements(user):
    """检查并授予用户已达成的成就。"""
    completed_lessons = LessonProgress.objects.filter(student=user).count()
    certificates_count = Certificate.objects.filter(student=user).count()
    discussions_count = Discussion.objects.filter(author=user).count()
    questions_count = CourseQA.objects.filter(author=user).count()
    logger.debug(
        "achievement_check user=%s lessons=%s certs=%s posts=%s questions=%s",
        user.username, completed_lessons, certificates_count,
        discussions_count, questions_count,
    )

    checks = {
        "first_lesson": completed_lessons >= 1,
        "lesson_10": completed_lessons >= 10,
        "lesson_50": completed_lessons >= 50,
        "lesson_100": completed_lessons >= 100,
        "first_cert": certificates_count >= 1,
        "cert_3": certificates_count >= 3,
        "cert_5": certificates_count >= 5,
        "first_post": discussions_count >= 1,
        "post_10": discussions_count >= 10,
        "first_question": questions_count >= 1,
    }

    granted = 0
    for code, met in checks.items():
        if met:
            ach = Achievement.objects.filter(code=code).first()
            if ach:
                _, created = UserAchievement.objects.get_or_create(
                    user=user, achievement=ach
                )
                if created:
                    granted += 1
                    logger.info(
                        "achievement_granted user=%s code=%s",
                        user.username, code,
                    )
    if granted == 0:
        logger.debug("achievement_no_new user=%s", user.username)


# ================== 课程日历 ==================


@login_required
def course_calendar(request):
    """综合日历：显示当前用户相关的所有事件。"""
    student = request.user
    logger.debug("course_calendar_view user=%s", student.username)
    enrolled_course_ids = Enrollment.objects.filter(student=student).values_list("course_id", flat=True)

    events = []
    for assignment in Assignment.objects.filter(course_id__in=enrolled_course_ids, due_date__isnull=False):
        events.append({
            "title": f"作业截止：{assignment.title}",
            "date": assignment.due_date.strftime("%Y-%m-%d"),
            "time": assignment.due_date.strftime("%H:%M"),
            "type": "assignment",
            "course": assignment.course.title,
        })
    for exam in Exam.objects.filter(course_id__in=enrolled_course_ids, start_time__isnull=False):
        events.append({
            "title": f"考试：{exam.title}",
            "date": exam.start_time.strftime("%Y-%m-%d"),
            "time": exam.start_time.strftime("%H:%M"),
            "type": "exam",
            "course": exam.course.title,
        })
    for ce in CourseEvent.objects.filter(course_id__in=enrolled_course_ids):
        events.append({
            "title": ce.title,
            "date": ce.start_time.strftime("%Y-%m-%d"),
            "time": ce.start_time.strftime("%H:%M"),
            "type": ce.event_type,
            "course": ce.course.title,
        })

    import json as json_lib
    events.sort(key=lambda x: x["date"])
    return render(request, "courses/calendar.html", {
        "events_json": json_lib.dumps(events, ensure_ascii=False),
        "events": events,
    })


@teacher_required
def teacher_event_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = CourseEventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.course = course
            event.save()
            logger.info(
                "course_event_created user=%s course_id=%s event_id=%s",
                request.user.username, course_id, event.id,
            )
            messages.success(request, "日历事件已创建。")
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "course_event_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CourseEventForm()
    return render(request, "courses/teacher_event_form.html", {
        "form": form, "course": course, "page_title": "添加日历事件",
    })


# ================== 教师数据分析 ==================


@teacher_required
def teacher_analytics(request, course_id):
    """教师课程数据分析详情页。"""
    import json as json_lib
    from datetime import timedelta

    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    enrollments = course.enrollments.select_related("student")
    total_students = enrollments.count()
    total_lessons_count = course.lessons.count()
    logger.debug(
        "teacher_analytics_view user=%s course_id=%s students=%s lessons=%s",
        request.user.username, course_id, total_students, total_lessons_count,
    )

    now = timezone.now()
    daily_labels = []
    daily_completions = []
    daily_enrollments = []
    for i in range(29, -1, -1):
        day = (now - timedelta(days=i)).date()
        daily_labels.append(day.strftime("%m-%d"))
        daily_completions.append(
            LessonProgress.objects.filter(
                lesson__course=course, completed_at__date=day
            ).count()
        )
        daily_enrollments.append(
            Enrollment.objects.filter(course=course, created_at__date=day).count()
        )

    student_progress = []
    for enroll in enrollments:
        done = LessonProgress.objects.filter(
            student=enroll.student, lesson__course=course
        ).count()
        pct = int(done / total_lessons_count * 100) if total_lessons_count else 0
        student_progress.append({
            "name": enroll.student.username,
            "completed": done,
            "total": total_lessons_count,
            "percent": pct,
        })
    student_progress.sort(key=lambda x: x["percent"], reverse=True)

    assignment_avg = AssignmentSubmission.objects.filter(
        assignment__course=course, grade__isnull=False
    ).aggregate(avg=Avg("grade"))["avg"]
    exam_avg = ExamSubmission.objects.filter(
        exam__course=course, score__isnull=False
    ).aggregate(avg=Avg("score"))["avg"]

    return render(request, "courses/teacher_analytics.html", {
        "course": course,
        "total_students": total_students,
        "total_lessons_count": total_lessons_count,
        "assignment_avg": assignment_avg,
        "exam_avg": exam_avg,
        "chart_labels": json_lib.dumps(daily_labels),
        "chart_completions": json_lib.dumps(daily_completions),
        "chart_enrollments": json_lib.dumps(daily_enrollments),
        "student_progress": student_progress,
    })


# ================== 课堂签到 ==================


@teacher_required
def teacher_checkin_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = CheckInForm(request.POST)
        if form.is_valid():
            ci = form.save(commit=False)
            ci.course = course
            ci.save()
            notify_count = 0
            for enroll in Enrollment.objects.filter(course=course).select_related("student"):
                Notification.objects.create(
                    user=enroll.student,
                    title=f"签到：{ci.title}",
                    message=f"课程《{course.title}》发起了签到，请在{ci.expire_minutes}分钟内完成。",
                    link=reverse("student_checkin", args=[ci.id]),
                )
                notify_count += 1
            logger.info(
                "checkin_created user=%s course_id=%s checkin_id=%s type=%s notified=%s",
                request.user.username, course_id, ci.id, ci.checkin_type, notify_count,
            )
            messages.success(request, "签到已发起。")
            return redirect("teacher_checkin_detail", checkin_id=ci.id)
        else:
            logger.error(
                "checkin_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CheckInForm()
    return render(request, "courses/teacher_checkin_form.html", {"form": form, "course": course})


@teacher_required
def teacher_checkin_detail(request, checkin_id):
    ci = get_object_or_404(CheckIn, id=checkin_id, course__teacher=request.user)
    records = ci.records.select_related("student")
    enrolled_count = Enrollment.objects.filter(course=ci.course).count()
    checked_count = records.count()
    return render(request, "courses/teacher_checkin_detail.html", {
        "checkin": ci, "records": records,
        "enrolled_count": enrolled_count, "checked_count": checked_count,
        "absent_count": enrolled_count - checked_count,
    })


@teacher_required
def teacher_checkin_close(request, checkin_id):
    ci = get_object_or_404(CheckIn, id=checkin_id, course__teacher=request.user)
    if request.method == "POST":
        ci.is_active = False
        ci.save()
        logger.info(
            "checkin_closed user=%s checkin_id=%s",
            request.user.username, checkin_id,
        )
        messages.success(request, "签到已关闭。")
    return redirect("teacher_checkin_detail", checkin_id=ci.id)


@student_required
def student_checkin(request, checkin_id):
    ci = get_object_or_404(CheckIn, id=checkin_id)
    if not Enrollment.objects.filter(course=ci.course, student=request.user).exists():
        logger.warning(
            "checkin_blocked_not_enrolled user=%s checkin_id=%s",
            request.user.username, checkin_id,
        )
        messages.error(request, "你未选修该课程。")
        return redirect("course_detail", course_id=ci.course.id)

    already = CheckInRecord.objects.filter(checkin=ci, student=request.user).exists()
    error = ""
    if request.method == "POST" and not already:
        if not ci.is_active or ci.is_expired:
            error = "签到已过期或已关闭。"
            logger.warning(
                "checkin_expired_or_closed user=%s checkin_id=%s is_active=%s is_expired=%s",
                request.user.username, checkin_id, ci.is_active, ci.is_expired,
            )
        elif ci.checkin_type == "code":
            user_code = request.POST.get("code", "").strip()
            if user_code != ci.code:
                error = "口令不正确。"
                logger.warning(
                    "checkin_wrong_code user=%s checkin_id=%s",
                    request.user.username, checkin_id,
                )
        if not error:
            CheckInRecord.objects.create(checkin=ci, student=request.user)
            logger.info(
                "checkin_success user=%s checkin_id=%s course_id=%s type=%s",
                request.user.username, checkin_id, ci.course.id, ci.checkin_type,
            )
            messages.success(request, "签到成功！")
            return redirect("student_checkin", checkin_id=ci.id)
    else:
        logger.debug(
            "checkin_view user=%s checkin_id=%s already=%s",
            request.user.username, checkin_id, already,
        )

    return render(request, "courses/student_checkin.html", {
        "checkin": ci, "already": already, "error": error,
    })


# ================== 章节测验 ==================


@teacher_required
def teacher_quiz_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = QuizForm(request.POST)
        form.fields["lesson"].queryset = course.lessons.all()
        if form.is_valid():
            quiz = form.save(commit=False)
            quiz.course = course
            quiz.save()
            logger.info(
                "quiz_created user=%s course_id=%s quiz_id=%s",
                request.user.username, course_id, quiz.id,
            )
            messages.success(request, "测验已创建，请添加题目。")
            return redirect("teacher_quiz_questions", quiz_id=quiz.id)
        else:
            logger.error(
                "quiz_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = QuizForm()
        form.fields["lesson"].queryset = course.lessons.all()
    return render(request, "courses/teacher_quiz_form.html", {
        "form": form, "course": course, "page_title": "创建章节测验",
    })


@teacher_required
def teacher_quiz_questions(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, course__teacher=request.user)
    questions = quiz.quiz_questions.all()
    if request.method == "POST":
        form = QuizQuestionForm(request.POST)
        if form.is_valid():
            q = form.save(commit=False)
            q.quiz = quiz
            q.save()
            logger.info(
                "quiz_question_added user=%s quiz_id=%s question_id=%s type=%s",
                request.user.username, quiz_id, q.id, q.question_type,
            )
            messages.success(request, "题目已添加。")
            return redirect("teacher_quiz_questions", quiz_id=quiz.id)
        else:
            logger.error(
                "quiz_question_add_invalid user=%s quiz_id=%s errors=%s",
                request.user.username, quiz_id, list(form.errors.keys()),
            )
    else:
        form = QuizQuestionForm(initial={"order": questions.count() + 1})
        logger.debug(
            "quiz_question_form user=%s quiz_id=%s existing=%s",
            request.user.username, quiz_id, questions.count(),
        )
    return render(request, "courses/teacher_quiz_questions.html", {
        "quiz": quiz, "questions": questions, "form": form,
    })


@teacher_required
def teacher_quiz_results(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, course__teacher=request.user)
    attempts = quiz.attempts.select_related("student").order_by("-score")
    avg_score = attempts.aggregate(avg=Avg("score"))["avg"]
    pass_count = sum(1 for a in attempts if a.passed)
    return render(request, "courses/teacher_quiz_results.html", {
        "quiz": quiz, "attempts": attempts, "avg_score": avg_score, "pass_count": pass_count,
    })


@student_required
def student_quiz_take(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    if not Enrollment.objects.filter(course=quiz.course, student=request.user).exists():
        logger.warning(
            "quiz_take_blocked_not_enrolled user=%s quiz_id=%s",
            request.user.username, quiz_id,
        )
        messages.error(request, "请先选课。")
        return redirect("course_detail", course_id=quiz.course.id)

    existing = QuizAttempt.objects.filter(quiz=quiz, student=request.user, finished_at__isnull=False).first()
    if existing:
        logger.debug(
            "quiz_take_already_attempted user=%s quiz_id=%s attempt_id=%s",
            request.user.username, quiz_id, existing.id,
        )
        return redirect("student_quiz_result", attempt_id=existing.id)

    questions = quiz.quiz_questions.all()
    if request.method == "POST":
        attempt = QuizAttempt.objects.create(
            quiz=quiz, student=request.user, total=quiz.total_points(),
        )
        score = 0
        for q in questions:
            if q.question_type == "multiple":
                user_ans = "".join(sorted(request.POST.getlist(f"q_{q.id}"))).upper()
            else:
                user_ans = request.POST.get(f"q_{q.id}", "").strip().upper()
            correct = user_ans == "".join(sorted(q.correct_answer.upper()))
            if correct:
                score += q.points
            QuizAnswerRecord.objects.create(
                attempt=attempt, question=q, user_answer=user_ans, is_correct=correct,
            )
        attempt.score = score
        attempt.finished_at = timezone.now()
        attempt.save()
        _check_achievements(request.user)
        logger.info(
            "quiz_attempt_finished user=%s quiz_id=%s attempt_id=%s score=%s/%s passed=%s",
            request.user.username, quiz_id, attempt.id,
            score, attempt.total, attempt.passed,
        )
        messages.success(request, f"测验完成！得分：{score}/{attempt.total}")
        return redirect("student_quiz_result", attempt_id=attempt.id)
    else:
        logger.debug(
            "quiz_take_view user=%s quiz_id=%s question_count=%s",
            request.user.username, quiz_id, len(questions),
        )

    return render(request, "courses/student_quiz_take.html", {
        "quiz": quiz, "questions": questions,
    })


@student_required
def student_quiz_result(request, attempt_id):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("quiz__course"), id=attempt_id, student=request.user,
    )
    logger.debug(
        "quiz_result_view user=%s attempt_id=%s score=%s",
        request.user.username, attempt_id, attempt.score,
    )
    answers = attempt.answers.select_related("question").order_by("question__order")
    return render(request, "courses/student_quiz_result.html", {
        "attempt": attempt, "answers": answers,
    })


@student_required
def student_wrong_questions(request):
    """错题本：汇总所有答错的题目。"""
    logger.debug("wrong_questions_view user=%s", request.user.username)
    wrong = QuizAnswerRecord.objects.filter(
        attempt__student=request.user, is_correct=False,
    ).select_related("question__quiz__course", "question").order_by("-attempt__finished_at")
    return render(request, "courses/wrong_questions.html", {"wrong_records": wrong})


# ================== 课程资源库 ==================


@teacher_required
def teacher_resource_add(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = CourseResourceForm(request.POST, request.FILES)
        if form.is_valid():
            res = form.save(commit=False)
            res.course = course
            res.save()
            logger.info(
                "resource_added user=%s course_id=%s resource_id=%s type=%s",
                request.user.username, course_id, res.id, res.resource_type,
            )
            messages.success(request, "资源已上传。")
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "resource_add_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CourseResourceForm()
    return render(request, "courses/teacher_resource_form.html", {
        "form": form, "course": course,
    })


@teacher_required
def teacher_resource_delete(request, resource_id):
    res = get_object_or_404(CourseResource, id=resource_id, course__teacher=request.user)
    course_id = res.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_resource_delete user=%s resource_id=%s method=%s",
            request.user.username,
            resource_id,
            request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    res.delete()
    logger.info(
        "resource_deleted user=%s resource_id=%s course_id=%s",
        request.user.username, resource_id, course_id,
    )
    messages.success(request, "资源已删除。")
    return redirect("teacher_course_detail", course_id=course_id)


@login_required
def course_resources(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    logger.debug(
        "course_resources_view user=%s course_id=%s",
        request.user.username, course_id,
    )
    resources = course.resources.all()
    return render(request, "courses/course_resources.html", {
        "course": course, "resources": resources,
    })


@login_required
def resource_download(request, resource_id):
    res = get_object_or_404(CourseResource, id=resource_id)
    if res.file:
        res.download_count += 1
        res.save(update_fields=["download_count"])
        logger.info(
            "resource_downloaded user=%s resource_id=%s kind=file count=%s",
            request.user.username, resource_id, res.download_count,
        )
        return redirect(res.file.url)
    elif res.link:
        res.download_count += 1
        res.save(update_fields=["download_count"])
        logger.info(
            "resource_downloaded user=%s resource_id=%s kind=link count=%s",
            request.user.username, resource_id, res.download_count,
        )
        return redirect(res.link)
    logger.error(
        "resource_download_unavailable user=%s resource_id=%s",
        request.user.username, resource_id,
    )
    messages.error(request, "资源不可用。")
    return redirect("course_resources", course_id=res.course.id)


# ================== 投票/问卷 ==================


@teacher_required
def teacher_poll_create(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    if request.method == "POST":
        form = PollForm(request.POST)
        options_text = request.POST.getlist("option_text")
        if form.is_valid():
            poll = form.save(commit=False)
            poll.course = course
            poll.save()
            opt_count = 0
            for i, text in enumerate(options_text):
                text = text.strip()
                if text:
                    PollOption.objects.create(poll=poll, text=text, order=i + 1)
                    opt_count += 1
            logger.info(
                "poll_created user=%s course_id=%s poll_id=%s options=%s",
                request.user.username, course_id, poll.id, opt_count,
            )
            messages.success(request, "投票已创建。")
            return redirect("teacher_course_detail", course_id=course.id)
        else:
            logger.error(
                "poll_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = PollForm()
    return render(request, "courses/teacher_poll_form.html", {"form": form, "course": course})


@teacher_required
def teacher_poll_close(request, poll_id):
    poll = get_object_or_404(Poll, id=poll_id, course__teacher=request.user)
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_poll_close user=%s poll_id=%s method=%s",
            request.user.username, poll_id, request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    poll.is_active = False
    poll.save()
    logger.info(
        "poll_closed user=%s poll_id=%s",
        request.user.username, poll_id,
    )
    messages.success(request, "投票已关闭。")
    return redirect("poll_detail", poll_id=poll.id)


@login_required
def poll_detail(request, poll_id):
    poll = get_object_or_404(Poll.objects.prefetch_related("options"), id=poll_id)
    user_voted = PollVote.objects.filter(option__poll=poll, voter=request.user).exists()
    enrolled = Enrollment.objects.filter(course=poll.course, student=request.user).exists()
    is_teacher = poll.course.teacher == request.user
    logger.debug(
        "poll_detail_view user=%s poll_id=%s voted=%s enrolled=%s is_teacher=%s",
        request.user.username, poll_id, user_voted, enrolled, is_teacher,
    )

    if request.method == "POST" and poll.is_active and not user_voted and enrolled:
        selected = request.POST.getlist("option")
        if not poll.allow_multiple and len(selected) > 1:
            logger.warning(
                "poll_vote_multiple_on_single user=%s poll_id=%s selected=%s",
                request.user.username, poll_id, selected,
            )
            messages.error(request, "此投票仅允许单选。")
        elif selected:
            for opt_id in selected:
                option = PollOption.objects.filter(id=opt_id, poll=poll).first()
                if option:
                    PollVote.objects.create(option=option, voter=request.user)
            logger.info(
                "poll_voted user=%s poll_id=%s options=%s",
                request.user.username, poll_id, selected,
            )
            messages.success(request, "投票成功。")
            return redirect("poll_detail", poll_id=poll.id)

    options_data = []
    for opt in poll.options.all():
        options_data.append({
            "option": opt, "count": opt.vote_count(), "percent": opt.vote_percent(),
        })

    return render(request, "courses/poll_detail.html", {
        "poll": poll, "options_data": options_data,
        "user_voted": user_voted, "enrolled": enrolled, "is_teacher": is_teacher,
    })


# ================== 小组学习 ==================


@teacher_required
def teacher_groups_manage(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    groups = course.study_groups.prefetch_related("members")
    enrollments = course.enrollments.select_related("student")

    if request.method == "POST":
        action = request.POST.get("action")
        logger.debug(
            "groups_manage_post user=%s course_id=%s action=%s",
            request.user.username, course_id, action,
        )
        if action == "create_group":
            name = request.POST.get("group_name", "").strip()
            if name:
                group = StudyGroup.objects.create(course=course, name=name)
                logger.info(
                    "group_created user=%s course_id=%s group_id=%s name=%s",
                    request.user.username, course_id, group.id, name,
                )
                messages.success(request, f"小组「{name}」已创建。")
            else:
                logger.error(
                    "group_create_empty_name user=%s course_id=%s",
                    request.user.username, course_id,
                )
        elif action == "add_member":
            group_id = request.POST.get("group_id")
            student_id = request.POST.get("student_id")
            group = StudyGroup.objects.filter(id=group_id, course=course).first()
            if group and student_id:
                group.members.add(student_id)
                logger.info(
                    "group_member_added user=%s group_id=%s student_id=%s",
                    request.user.username, group_id, student_id,
                )
                messages.success(request, "成员已添加。")
            else:
                logger.warning(
                    "group_member_add_failed user=%s group_id=%s student_id=%s",
                    request.user.username, group_id, student_id,
                )
        elif action == "set_leader":
            group_id = request.POST.get("group_id")
            student_id = request.POST.get("student_id")
            group = StudyGroup.objects.filter(id=group_id, course=course).first()
            if group and student_id:
                group.leader_id = student_id
                group.save()
                logger.info(
                    "group_leader_set user=%s group_id=%s leader_id=%s",
                    request.user.username, group_id, student_id,
                )
                messages.success(request, "组长已设置。")
        elif action == "auto_group":
            try:
                size = int(request.POST.get("group_size", 4))
            except (TypeError, ValueError):
                logger.error(
                    "auto_group_invalid_size user=%s raw=%s",
                    request.user.username, request.POST.get("group_size"),
                )
                size = 4
            students = list(enrollments.values_list("student_id", flat=True))
            import random
            random.shuffle(students)
            idx = 1
            for i in range(0, len(students), size):
                chunk = students[i:i + size]
                g = StudyGroup.objects.create(course=course, name=f"第{idx}组")
                g.members.set(chunk)
                if chunk:
                    g.leader_id = chunk[0]
                    g.save()
                idx += 1
            logger.info(
                "auto_group_done user=%s course_id=%s size=%s groups=%s students=%s",
                request.user.username, course_id, size, idx - 1, len(students),
            )
            messages.success(request, f"自动分组完成，共{idx - 1}个小组。")
        return redirect("teacher_groups_manage", course_id=course.id)

    return render(request, "courses/teacher_groups_manage.html", {
        "course": course, "groups": groups, "enrollments": enrollments,
    })


@teacher_required
def teacher_group_task_create(request, group_id):
    group = get_object_or_404(StudyGroup, id=group_id, course__teacher=request.user)
    if request.method == "POST":
        form = GroupTaskForm(request.POST, request.FILES)
        if form.is_valid():
            task = form.save(commit=False)
            task.group = group
            task.save()
            logger.info(
                "group_task_created user=%s group_id=%s task_id=%s",
                request.user.username, group_id, task.id,
            )
            messages.success(request, "小组任务已发布。")
            return redirect("teacher_groups_manage", course_id=group.course.id)
        else:
            logger.error(
                "group_task_create_invalid user=%s group_id=%s errors=%s",
                request.user.username, group_id, list(form.errors.keys()),
            )
    else:
        form = GroupTaskForm()
    return render(request, "courses/teacher_group_task_form.html", {
        "form": form, "group": group,
    })


@student_required
def student_group_detail(request, group_id):
    group = get_object_or_404(StudyGroup.objects.prefetch_related("members", "tasks"), id=group_id)
    if not group.members.filter(id=request.user.id).exists():
        logger.warning(
            "group_detail_blocked_not_member user=%s group_id=%s",
            request.user.username, group_id,
        )
        messages.error(request, "你不是该小组成员。")
        return redirect("course_detail", course_id=group.course.id)

    logger.debug(
        "group_detail_view user=%s group_id=%s",
        request.user.username, group_id,
    )
    tasks = group.tasks.all()
    for task in tasks:
        task.my_submission = GroupTaskSubmission.objects.filter(task=task, submitted_by=request.user).first()

    return render(request, "courses/student_group_detail.html", {
        "group": group, "tasks": tasks,
    })


@student_required
def student_group_task_submit(request, task_id):
    task = get_object_or_404(GroupTask, id=task_id)
    if not task.group.members.filter(id=request.user.id).exists():
        logger.warning(
            "group_task_submit_blocked_not_member user=%s task_id=%s",
            request.user.username, task_id,
        )
        messages.error(request, "你不是该小组成员。")
        return redirect("course_detail", course_id=task.group.course.id)

    existing = GroupTaskSubmission.objects.filter(task=task, submitted_by=request.user).first()
    if request.method == "POST":
        form = GroupTaskSubmissionForm(request.POST, request.FILES, instance=existing)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.task = task
            sub.submitted_by = request.user
            sub.save()
            logger.info(
                "group_task_submitted user=%s task_id=%s submission_id=%s",
                request.user.username, task_id, sub.id,
            )
            messages.success(request, "提交成功。")
            return redirect("student_group_detail", group_id=task.group.id)
        else:
            logger.error(
                "group_task_submit_invalid user=%s task_id=%s errors=%s",
                request.user.username, task_id, list(form.errors.keys()),
            )
    else:
        form = GroupTaskSubmissionForm(instance=existing)
    return render(request, "courses/student_group_task_submit.html", {
        "form": form, "task": task,
    })


# ================== 学习报告 ==================


@student_required
def student_learning_report(request):
    """个人学习报告页面。"""
    student = request.user
    logger.debug("learning_report_view user=%s", student.username)
    enrolled = Enrollment.objects.filter(student=student).count()
    completed_lessons = LessonProgress.objects.filter(student=student).count()
    certs = Certificate.objects.filter(student=student).count()
    achievements_earned = UserAchievement.objects.filter(user=student).count()
    discussions_count = Discussion.objects.filter(author=student).count()
    questions_count = CourseQA.objects.filter(author=student).count()
    notes_count = LessonNote.objects.filter(student=student).count()

    quiz_attempts = QuizAttempt.objects.filter(student=student, finished_at__isnull=False)
    quiz_count = quiz_attempts.count()
    quiz_avg = quiz_attempts.aggregate(avg=Avg("score"))["avg"] or 0
    quiz_pass_count = sum(1 for a in quiz_attempts if a.passed)

    assignment_subs = AssignmentSubmission.objects.filter(student=student)
    assignment_count = assignment_subs.count()
    assignment_avg = assignment_subs.filter(grade__isnull=False).aggregate(avg=Avg("grade"))["avg"]

    exam_subs = ExamSubmission.objects.filter(student=student)
    exam_count = exam_subs.count()
    exam_avg = exam_subs.filter(score__isnull=False).aggregate(avg=Avg("score"))["avg"]

    checkin_count = CheckInRecord.objects.filter(student=student).count()

    from datetime import timedelta
    now = timezone.now()
    chart_labels = []
    chart_data = []
    for i in range(29, -1, -1):
        day = (now - timedelta(days=i)).date()
        chart_labels.append(day.strftime("%m-%d"))
        chart_data.append(LessonProgress.objects.filter(student=student, completed_at__date=day).count())

    import json as json_lib
    course_progress = []
    for enroll in Enrollment.objects.filter(student=student).select_related("course"):
        total = enroll.course.lessons.count()
        done = LessonProgress.objects.filter(student=student, lesson__course=enroll.course).count()
        course_progress.append({
            "title": enroll.course.title,
            "total": total,
            "done": done,
            "percent": int(done / total * 100) if total else 0,
        })

    return render(request, "courses/learning_report.html", {
        "enrolled": enrolled, "completed_lessons": completed_lessons,
        "certs": certs, "achievements_earned": achievements_earned,
        "discussions_count": discussions_count, "questions_count": questions_count,
        "notes_count": notes_count, "quiz_count": quiz_count,
        "quiz_avg": quiz_avg, "quiz_pass_count": quiz_pass_count,
        "assignment_count": assignment_count, "assignment_avg": assignment_avg,
        "exam_count": exam_count, "exam_avg": exam_avg,
        "checkin_count": checkin_count,
        "chart_labels": json_lib.dumps(chart_labels),
        "chart_data": json_lib.dumps(chart_data),
        "course_progress": course_progress,
    })


# ================== 任务面板 ==================


@student_required
def course_task_panel(request, course_id):
    """学习通式任务驱动面板：显示每个课时的任务点完成情况。"""
    course = get_object_or_404(Course, id=course_id)
    if not Enrollment.objects.filter(course=course, student=request.user).exists():
        logger.warning(
            "task_panel_blocked_not_enrolled user=%s course_id=%s",
            request.user.username, course_id,
        )
        messages.error(request, "请先选课。")
        return redirect("course_detail", course_id=course.id)
    logger.debug(
        "task_panel_view user=%s course_id=%s",
        request.user.username, course_id,
    )

    lessons = course.lessons.prefetch_related("task_points").all()
    completed_ids = set(
        TaskPointCompletion.objects.filter(
            student=request.user, task_point__lesson__course=course,
        ).values_list("task_point_id", flat=True)
    )
    completed_lessons = set(
        LessonProgress.objects.filter(
            student=request.user, lesson__course=course,
        ).values_list("lesson_id", flat=True)
    )

    total_points = 0
    done_points = 0
    lesson_data = []
    for lesson in lessons:
        tp_list = list(lesson.task_points.all())
        if not tp_list:
            _auto_create_task_points(lesson)
            tp_list = list(lesson.task_points.all())
        lesson_done = 0
        points = []
        for tp in tp_list:
            is_done = tp.id in completed_ids
            if is_done:
                lesson_done += 1
            points.append({"tp": tp, "done": is_done})
        total_points += len(tp_list)
        done_points += lesson_done
        lesson_data.append({
            "lesson": lesson,
            "points": points,
            "total": len(tp_list),
            "done": lesson_done,
            "lesson_completed": lesson.id in completed_lessons,
            "percent": int(lesson_done / len(tp_list) * 100) if tp_list else 0,
        })

    overall_percent = int(done_points / total_points * 100) if total_points else 0

    # 课程总任务汇总（作业、考试、测验）
    assignments = list(course.assignments.all())
    exams = list(course.exams.all())
    quizzes = list(course.quizzes.filter(is_published=True))
    for a in assignments:
        a.submitted = AssignmentSubmission.objects.filter(assignment=a, student=request.user).exists()
    for e in exams:
        e.submitted = ExamSubmission.objects.filter(exam=e, student=request.user).exists()
    for q in quizzes:
        q.attempted = QuizAttempt.objects.filter(quiz=q, student=request.user, finished_at__isnull=False).exists()

    return render(request, "courses/task_panel.html", {
        "course": course,
        "lesson_data": lesson_data,
        "total_points": total_points,
        "done_points": done_points,
        "overall_percent": overall_percent,
        "assignments": assignments,
        "exams": exams,
        "quizzes": quizzes,
    })


def _auto_create_task_points(lesson):
    """Auto-create task points for a lesson based on its content."""
    order = 1
    if lesson.video:
        TaskPoint.objects.get_or_create(
            lesson=lesson, point_type="video",
            defaults={"title": "观看视频", "order": order},
        )
        order += 1
    if lesson.attachment:
        TaskPoint.objects.get_or_create(
            lesson=lesson, point_type="material",
            defaults={"title": "下载课件", "order": order},
        )
        order += 1
    TaskPoint.objects.get_or_create(
        lesson=lesson, point_type="lesson",
        defaults={"title": "完成课时学习", "order": order},
    )


@student_required
def task_point_complete(request, point_id):
    """标记某个任务点为已完成。"""
    tp = get_object_or_404(TaskPoint, id=point_id)
    if not Enrollment.objects.filter(course=tp.lesson.course, student=request.user).exists():
        logger.warning(
            "task_point_complete_blocked_not_enrolled user=%s point_id=%s",
            request.user.username, point_id,
        )
        messages.error(request, "你未选修该课程。")
        return redirect("course_detail", course_id=tp.lesson.course.id)

    _, created = TaskPointCompletion.objects.get_or_create(
        task_point=tp, student=request.user
    )
    if created:
        logger.info(
            "task_point_completed user=%s point_id=%s type=%s",
            request.user.username, point_id, tp.point_type,
        )
    else:
        logger.debug(
            "task_point_already_done user=%s point_id=%s",
            request.user.username, point_id,
        )
    messages.success(request, f"任务点「{tp.title}」已完成。")
    return redirect("course_task_panel", course_id=tp.lesson.course.id)


# ================== 讨论点赞/置顶/精华 ==================


@login_required
def discussion_like(request, discussion_id):
    d = get_object_or_404(Discussion, id=discussion_id)
    if request.user in d.likes.all():
        d.likes.remove(request.user)
        logger.info(
            "discussion_unliked user=%s discussion_id=%s",
            request.user.username, discussion_id,
        )
    else:
        d.likes.add(request.user)
        logger.info(
            "discussion_liked user=%s discussion_id=%s",
            request.user.username, discussion_id,
        )
    return redirect("course_detail", course_id=d.course.id)


@teacher_required
def discussion_toggle_pin(request, discussion_id):
    d = get_object_or_404(Discussion, id=discussion_id, course__teacher=request.user)
    if request.method == "POST":
        d.is_pinned = not d.is_pinned
        d.save(update_fields=["is_pinned"])
        logger.info(
            "discussion_pin_toggled user=%s discussion_id=%s is_pinned=%s",
            request.user.username, discussion_id, d.is_pinned,
        )
    return redirect("course_detail", course_id=d.course.id)


@teacher_required
def discussion_toggle_essence(request, discussion_id):
    d = get_object_or_404(Discussion, id=discussion_id, course__teacher=request.user)
    if request.method == "POST":
        d.is_essence = not d.is_essence
        d.save(update_fields=["is_essence"])
        logger.info(
            "discussion_essence_toggled user=%s discussion_id=%s is_essence=%s",
            request.user.username, discussion_id, d.is_essence,
        )
    return redirect("course_detail", course_id=d.course.id)


# ================== 视频断点续播/学习时长 ==================


@login_required
def video_progress_save(request, lesson_id):
    """AJAX: save video playback position and accumulate study duration."""
    if request.method != "POST":
        from django.http import JsonResponse
        logger.warning(
            "invalid_method video_progress_save user=%s lesson_id=%s method=%s",
            getattr(request.user, "username", "anonymous"),
            lesson_id, request.method,
        )
        return JsonResponse({"error": "POST required"}, status=405)

    from django.http import JsonResponse
    lesson = get_object_or_404(Lesson, id=lesson_id)
    try:
        current_time = float(request.POST.get("current_time", 0))
        duration = float(request.POST.get("duration", 0))
    except (TypeError, ValueError):
        logger.error(
            "video_progress_invalid_input user=%s lesson_id=%s current_time=%s duration=%s",
            request.user.username, lesson_id,
            request.POST.get("current_time"), request.POST.get("duration"),
        )
        return JsonResponse({"error": "invalid input"}, status=400)

    vp, _ = VideoProgress.objects.update_or_create(
        student=request.user, lesson=lesson,
        defaults={"current_time": current_time, "duration": duration},
    )
    logger.debug(
        "video_progress_saved user=%s lesson_id=%s current=%.1f duration=%.1f",
        request.user.username, lesson_id, current_time, duration,
    )

    add_seconds = int(float(request.POST.get("elapsed", 0)))
    if add_seconds > 0:
        today = timezone.now().date()
        sd, created = StudyDuration.objects.get_or_create(
            student=request.user, course=lesson.course, date=today,
            defaults={"duration_seconds": 0},
        )
        sd.duration_seconds += min(add_seconds, 300)
        sd.save(update_fields=["duration_seconds"])
        logger.debug(
            "study_duration_accumulated user=%s course_id=%s add=%s total=%s",
            request.user.username, lesson.course.id,
            min(add_seconds, 300), sd.duration_seconds,
        )

    return JsonResponse({"status": "ok", "saved_time": current_time})


# ================== 教师批改小组任务 ==================


@teacher_required
def teacher_group_task_submissions(request, task_id):
    task = get_object_or_404(GroupTask, id=task_id, group__course__teacher=request.user)
    submissions = task.submissions.select_related("submitted_by")
    return render(request, "courses/teacher_group_task_submissions.html", {
        "task": task, "submissions": submissions,
    })


@teacher_required
def teacher_grade_group_task(request, submission_id):
    sub = get_object_or_404(GroupTaskSubmission, id=submission_id, task__group__course__teacher=request.user)
    if request.method == "POST":
        form = GroupTaskGradeForm(request.POST, instance=sub)
        if form.is_valid():
            form.save()
            logger.info(
                "group_task_graded user=%s submission_id=%s score=%s",
                request.user.username, submission_id, sub.score,
            )
            messages.success(request, "评分已保存。")
            return redirect("teacher_group_task_submissions", task_id=sub.task.id)
        else:
            logger.error(
                "group_task_grade_invalid user=%s submission_id=%s errors=%s",
                request.user.username, submission_id, list(form.errors.keys()),
            )
    else:
        form = GroupTaskGradeForm(instance=sub)
    return render(request, "courses/teacher_grade_group_task.html", {
        "form": form, "submission": sub,
    })


# ================== 课程大纲/知识图谱 ==================


@teacher_required
def teacher_outline_manage(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    nodes = course.outline_nodes.select_related("parent", "lesson")
    if request.method == "POST":
        form = CourseOutlineForm(request.POST)
        form.fields["parent"].queryset = course.outline_nodes.all()
        form.fields["lesson"].queryset = course.lessons.all()
        if form.is_valid():
            node = form.save(commit=False)
            node.course = course
            node.save()
            logger.info(
                "outline_node_created user=%s course_id=%s node_id=%s",
                request.user.username, course_id, node.id,
            )
            messages.success(request, "大纲节点已添加。")
            return redirect("teacher_outline_manage", course_id=course.id)
        else:
            logger.error(
                "outline_node_create_invalid user=%s course_id=%s errors=%s",
                request.user.username, course_id, list(form.errors.keys()),
            )
    else:
        form = CourseOutlineForm()
        form.fields["parent"].queryset = course.outline_nodes.all()
        form.fields["lesson"].queryset = course.lessons.all()
    return render(request, "courses/teacher_outline_manage.html", {
        "course": course, "nodes": nodes, "form": form,
    })


@teacher_required
def teacher_outline_delete(request, node_id):
    node = get_object_or_404(CourseOutline, id=node_id, course__teacher=request.user)
    course_id = node.course.id
    if request.method != "POST":
        logger.warning(
            "invalid_method teacher_outline_delete user=%s node_id=%s method=%s",
            request.user.username, node_id, request.method,
        )
        return HttpResponseNotAllowed(["POST"])
    node.delete()
    logger.info(
        "outline_node_deleted user=%s node_id=%s course_id=%s",
        request.user.username, node_id, course_id,
    )
    messages.success(request, "节点已删除。")
    return redirect("teacher_outline_manage", course_id=course_id)


@login_required
def course_outline(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    logger.debug(
        "course_outline_view user=%s course_id=%s",
        request.user.username, course_id,
    )
    nodes = course.outline_nodes.select_related("parent", "lesson")
    root_nodes = [n for n in nodes if n.parent is None]

    def build_tree(parent_node, all_nodes):
        children = [n for n in all_nodes if n.parent_id == parent_node.id]
        return {"node": parent_node, "children": [build_tree(c, all_nodes) for c in children]}

    tree = [build_tree(r, nodes) for r in root_nodes]
    return render(request, "courses/course_outline.html", {
        "course": course, "tree": tree,
    })


# ================== 学习时长排行榜 ==================


@login_required
def study_duration_ranking(request, course_id=None):
    from django.db.models import Sum
    logger.debug(
        "study_duration_ranking_view user=%s course_id=%s",
        request.user.username, course_id,
    )
    if course_id:
        course = get_object_or_404(Course, id=course_id)
        ranking = (
            StudyDuration.objects.filter(course=course)
            .values("student__username", "student__id")
            .annotate(total=Sum("duration_seconds"))
            .order_by("-total")[:50]
        )
        title = f"《{course.title}》学习时长排行"
    else:
        course = None
        ranking = (
            StudyDuration.objects.all()
            .values("student__username", "student__id")
            .annotate(total=Sum("duration_seconds"))
            .order_by("-total")[:50]
        )
        title = "全站学习时长排行"

    for r in ranking:
        total = r["total"]
        h, remainder = divmod(total, 3600)
        m, _ = divmod(remainder, 60)
        r["display"] = f"{h}h{m:02d}m" if h else f"{m}m"

    return render(request, "courses/study_duration_ranking.html", {
        "ranking": ranking, "course": course, "title": title,
    })


# ================== 课程推荐 ==================


@student_required
def recommended_courses(request):
    """基于已选课程的分类和标签推荐相似课程。"""
    logger.debug("recommended_courses_view user=%s", request.user.username)
    enrolled_ids = set(
        Enrollment.objects.filter(student=request.user).values_list("course_id", flat=True)
    )
    fav_ids = set(
        CourseFavorite.objects.filter(student=request.user).values_list("course_id", flat=True)
    )
    my_courses = Course.objects.filter(id__in=enrolled_ids | fav_ids)
    my_categories = set(my_courses.exclude(category="").values_list("category", flat=True))
    my_tags_raw = my_courses.exclude(tags="").values_list("tags", flat=True)
    my_tags = set()
    for tags_str in my_tags_raw:
        for t in tags_str.split(","):
            t = t.strip()
            if t:
                my_tags.add(t)

    recommend_qs = Course.objects.filter(is_published=True).exclude(id__in=enrolled_ids).select_related("teacher")
    if my_categories or my_tags:
        q_filter = Q()
        for cat in my_categories:
            q_filter |= Q(category__iexact=cat)
        for tag in my_tags:
            q_filter |= Q(tags__icontains=tag)
        recommend_qs = recommend_qs.filter(q_filter).distinct()

    recommend_qs = recommend_qs.annotate(
        avg_rating=Avg("reviews__rating"),
        enroll_count=Count("enrollments", distinct=True),
    ).order_by("-enroll_count", "-avg_rating")[:12]

    return render(request, "courses/recommended_courses.html", {
        "courses": recommend_qs,
    })
