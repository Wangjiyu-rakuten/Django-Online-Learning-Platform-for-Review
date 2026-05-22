"""E2E 用：在测试数据库中构造用户与课程数据。"""
from __future__ import annotations

import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.models import UserProfile
from courses.models import (
    Announcement,
    Assignment,
    AssignmentSubmission,
    CheckIn,
    Course,
    CourseOutline,
    CourseResource,
    Enrollment,
    Exam,
    ExamSubmission,
    GroupTask,
    Lesson,
    Message,
    Poll,
    PollOption,
    Quiz,
    QuizQuestion,
    StudyGroup,
    StudyPlan,
)
from playwright.sync_api import Page

User = get_user_model()

DEFAULT_PASSWORD = "E2E_Secure_1!"


def make_student() -> tuple[User, str, str]:
    name = f"e2e_stu_{uuid.uuid4().hex[:10]}"
    user = User.objects.create_user(username=name, password=DEFAULT_PASSWORD)
    UserProfile.objects.create(user=user, role=UserProfile.Role.STUDENT)
    return user, name, DEFAULT_PASSWORD


def make_teacher() -> tuple[User, str, str]:
    name = f"e2e_tch_{uuid.uuid4().hex[:10]}"
    user = User.objects.create_user(username=name, password=DEFAULT_PASSWORD)
    UserProfile.objects.create(user=user, role=UserProfile.Role.TEACHER)
    return user, name, DEFAULT_PASSWORD


def make_published_course(teacher: User, title: str | None = None) -> Course:
    if title is None:
        title = f"E2E课程{uuid.uuid4().hex[:6]}"
    return Course.objects.create(
        title=title,
        teacher=teacher,
        description="E2E 数据",
        is_published=True,
    )


def enroll(student: User, course: Course) -> Enrollment:
    return Enrollment.objects.get_or_create(student=student, course=course)[0]


def add_lesson(course: Course, order: int = 1) -> Lesson:
    return Lesson.objects.create(
        course=course, title="E2E课时1", order=order
    )


def add_assignment(course: Course, title: str | None = None) -> Assignment:
    if title is None:
        title = f"E2E作业{uuid.uuid4().hex[:4]}"
    return Assignment.objects.create(
        course=course,
        title=title,
        description="E2E",
    )


def add_assignment_past_due(course: Course, title: str | None = None) -> Assignment:
    """已截止作业（用于验证拒绝提交的负路径）。"""
    if title is None:
        title = f"E2E过期作业{uuid.uuid4().hex[:4]}"
    return Assignment.objects.create(
        course=course,
        title=title,
        description="E2E",
        due_date=timezone.now() - timedelta(hours=1),
    )


def add_exam_past_window(course: Course, title: str | None = None) -> Exam:
    """已结束的考试。"""
    if title is None:
        title = f"E2E过期考试{uuid.uuid4().hex[:4]}"
    now = timezone.now()
    return Exam.objects.create(
        course=course,
        title=title,
        description="E2E",
        start_time=now - timedelta(hours=3),
        end_time=now - timedelta(hours=1),
    )


def add_exam_not_started(course: Course, title: str | None = None) -> Exam:
    """尚未开始的考试。"""
    if title is None:
        title = f"E2E未开始考试{uuid.uuid4().hex[:4]}"
    now = timezone.now()
    return Exam.objects.create(
        course=course,
        title=title,
        description="E2E",
        start_time=now + timedelta(hours=1),
        end_time=now + timedelta(hours=4),
    )


def add_announcement(course: Course, title: str | None = None) -> Announcement:
    if title is None:
        title = f"E2E公告{uuid.uuid4().hex[:4]}"
    return Announcement.objects.create(course=course, title=title, content="E2E 公告正文。")


def add_submission(assignment: Assignment, student) -> AssignmentSubmission:
    return AssignmentSubmission.objects.create(
        assignment=assignment,
        student=student,
        answer_text="E2E 预置提交",
    )


def add_exam_submission(exam: Exam, student) -> ExamSubmission:
    return ExamSubmission.objects.create(
        exam=exam,
        student=student,
        answer_text="E2E 预置答卷",
    )


def add_exam_in_window(course: Course, title: str | None = None) -> Exam:
    """考试在时间窗内（可提交）。"""
    if title is None:
        title = f"E2E考试{uuid.uuid4().hex[:4]}"
    now = timezone.now()
    return Exam.objects.create(
        course=course,
        title=title,
        description="E2E",
        start_time=now - timedelta(hours=1),
        end_time=now + timedelta(hours=2),
    )


def add_message(sender, receiver, subject: str = "E2E私信", content: str = "测试内容") -> Message:
    return Message.objects.create(
        sender=sender, receiver=receiver, subject=subject, content=content
    )


def add_link_resource(course: Course, title: str | None = None) -> CourseResource:
    if title is None:
        title = f"E2E资源{uuid.uuid4().hex[:4]}"
    return CourseResource.objects.create(
        course=course,
        title=title,
        resource_type=CourseResource.ResourceType.LINK,
        link="https://example.com/e2e",
    )


def add_poll_with_options(course: Course, title: str | None = None) -> Poll:
    if title is None:
        title = f"E2E投票{uuid.uuid4().hex[:4]}"
    poll = Poll.objects.create(
        course=course,
        title=title,
        description="E2E",
        poll_type=Poll.PollType.VOTE,
        is_active=True,
    )
    PollOption.objects.create(poll=poll, text="选项甲", order=1)
    PollOption.objects.create(poll=poll, text="选项乙", order=2)
    return poll


def add_study_group(course: Course, name: str, *members: User) -> StudyGroup:
    group = StudyGroup.objects.create(course=course, name=name)
    if members:
        group.members.add(*members)
    return group


def add_group_task(group: StudyGroup, title: str | None = None) -> GroupTask:
    if title is None:
        title = f"E2E小组任务{uuid.uuid4().hex[:4]}"
    return GroupTask.objects.create(group=group, title=title, description="E2E")


def add_checkin(course: Course, title: str = "E2E课堂签到") -> CheckIn:
    return CheckIn.objects.create(
        course=course,
        title=title,
        checkin_type=CheckIn.CheckInType.NORMAL,
        is_active=True,
        expire_minutes=60,
    )


def add_code_checkin(course: Course, code: str = "E2EOK", title: str = "E2E口令签到") -> CheckIn:
    return CheckIn.objects.create(
        course=course,
        title=title,
        checkin_type=CheckIn.CheckInType.CODE,
        code=code,
        is_active=True,
        expire_minutes=60,
    )


def add_study_plan(student: User, title: str | None = None) -> StudyPlan:
    if title is None:
        title = f"E2E计划{uuid.uuid4().hex[:4]}"
    today = timezone.now().date()
    return StudyPlan.objects.create(
        student=student,
        title=title,
        description="E2E",
        weekly_hours=5,
        weekly_lessons=3,
        start_date=today,
        end_date=today + timedelta(days=30),
    )


def add_quiz_with_single_question(
    course: Course, lesson: Lesson | None, title: str | None = None
) -> Quiz:
    if title is None:
        title = f"E2E测验{uuid.uuid4().hex[:4]}"
    quiz = Quiz.objects.create(
        course=course,
        lesson=lesson,
        title=title,
        pass_score=60,
        is_published=True,
    )
    QuizQuestion.objects.create(
        quiz=quiz,
        question_type=QuizQuestion.QuestionType.SINGLE,
        content="1+1 等于几？",
        option_a="2",
        option_b="3",
        option_c="",
        option_d="",
        correct_answer="A",
        points=10,
        order=1,
    )
    return quiz


def add_outline_root(course: Course, title: str = "第一章 导论") -> CourseOutline:
    return CourseOutline.objects.create(course=course, title=title, order=1)


def login_student_page(page: Page, base: str, username: str, password: str) -> None:
    page.goto(f"{base}/accounts/student/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="登录学生账号").click()


def login_teacher_page(page: Page, base: str, username: str, password: str) -> None:
    page.goto(f"{base}/accounts/teacher/login/")
    page.locator("#id_username").fill(username)
    page.locator("#id_password").fill(password)
    page.get_by_role("button", name="登录教师账号").click()
