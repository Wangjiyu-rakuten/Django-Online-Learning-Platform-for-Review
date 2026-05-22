from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase

from accounts.models import Notification, UserProfile
from .models import (
    Achievement,
    Assignment,
    AssignmentSubmission,
    Certificate,
    Course,
    CourseOutline,
    CourseResource,
    CourseReview,
    Discussion,
    Enrollment,
    Exam,
    ExamSubmission,
    Lesson,
    LessonProgress,
    Quiz,
    QuizAnswerRecord,
    QuizAttempt,
    QuizQuestion,
    StudyDuration,
    UserAchievement,
    VideoProgress,
)
from .tasks import (
    check_achievements_task,
    send_notification_task,
    try_issue_certificate_task,
)

User = get_user_model()


class CourseSecurityTests(TestCase):
    def setUp(self):
        self.teacher = self._create_user_with_role("teacher_owner", UserProfile.Role.TEACHER)
        self.other_teacher = self._create_user_with_role(
            "teacher_other", UserProfile.Role.TEACHER
        )
        self.student = self._create_user_with_role("student_1", UserProfile.Role.STUDENT)

        self.course = Course.objects.create(
            title="Python 101",
            teacher=self.teacher,
            description="intro",
            is_published=True,
        )
        self.assignment = Assignment.objects.create(
            course=self.course, title="HW1", description="desc"
        )
        self.exam = Exam.objects.create(course=self.course, title="Midterm", description="desc")
        self.lesson = Lesson.objects.create(course=self.course, title="L1", order=1)

    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_assignment_submit_requires_enrollment(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "my answer"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("course_detail", args=[self.course.id])
        )
        self.assertEqual(AssignmentSubmission.objects.count(), 0)

    def test_exam_submit_requires_enrollment(self):
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("exam_submit", args=[self.exam.id]),
            {"answer_text": "my exam answer"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("course_detail", args=[self.course.id])
        )
        self.assertEqual(ExamSubmission.objects.count(), 0)

    def test_assignment_submit_succeeds_after_enrollment(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "my answer"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("course_detail", args=[self.course.id])
        )
        self.assertEqual(AssignmentSubmission.objects.count(), 1)

    def test_exam_submit_succeeds_after_enrollment(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("exam_submit", args=[self.exam.id]),
            {"answer_text": "my answer"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("course_detail", args=[self.course.id])
        )
        self.assertEqual(ExamSubmission.objects.count(), 1)

    def test_other_teacher_cannot_edit_lesson(self):
        self.client.force_login(self.other_teacher)

        response = self.client.get(reverse("teacher_lesson_edit", args=[self.lesson.id]))

        self.assertEqual(response.status_code, 404)

    def test_owner_teacher_can_delete_lesson(self):
        self.client.force_login(self.teacher)

        response = self.client.post(reverse("teacher_lesson_delete", args=[self.lesson.id]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Lesson.objects.filter(id=self.lesson.id).exists())

    def test_other_teacher_cannot_delete_assignment(self):
        self.client.force_login(self.other_teacher)

        response = self.client.post(
            reverse("teacher_assignment_delete", args=[self.assignment.id])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Assignment.objects.filter(id=self.assignment.id).exists())

    def test_owner_teacher_can_delete_exam(self):
        self.client.force_login(self.teacher)

        response = self.client.post(reverse("teacher_exam_delete", args=[self.exam.id]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Exam.objects.filter(id=self.exam.id).exists())

    def test_teacher_delete_endpoints_require_post(self):
        self.client.force_login(self.teacher)

        lesson_resp = self.client.get(reverse("teacher_lesson_delete", args=[self.lesson.id]))
        assignment_resp = self.client.get(
            reverse("teacher_assignment_delete", args=[self.assignment.id])
        )
        exam_resp = self.client.get(reverse("teacher_exam_delete", args=[self.exam.id]))

        self.assertEqual(lesson_resp.status_code, 405)
        self.assertEqual(assignment_resp.status_code, 405)
        self.assertEqual(exam_resp.status_code, 405)

    def test_assignment_resubmit_updates_existing_submission(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)

        self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "first answer"},
        )
        self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "second answer"},
        )

        self.assertEqual(AssignmentSubmission.objects.count(), 1)
        sub = AssignmentSubmission.objects.get(
            assignment=self.assignment, student=self.student
        )
        self.assertEqual(sub.answer_text, "second answer")

    def test_assignment_submit_blocked_after_due_date(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.assignment.due_date = timezone.now() - timedelta(hours=1)
        self.assignment.save(update_fields=["due_date"])
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "late answer"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(AssignmentSubmission.objects.count(), 0)

    def test_exam_resubmit_updates_existing_submission(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.exam.start_time = timezone.now() - timedelta(hours=1)
        self.exam.end_time = timezone.now() + timedelta(hours=1)
        self.exam.save(update_fields=["start_time", "end_time"])
        self.client.force_login(self.student)

        self.client.post(
            reverse("exam_submit", args=[self.exam.id]),
            {"answer_text": "first exam"},
        )
        self.client.post(
            reverse("exam_submit", args=[self.exam.id]),
            {"answer_text": "second exam"},
        )

        self.assertEqual(ExamSubmission.objects.count(), 1)
        sub = ExamSubmission.objects.get(exam=self.exam, student=self.student)
        self.assertEqual(sub.answer_text, "second exam")

    def test_exam_submit_blocked_outside_time_window(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.exam.start_time = timezone.now() + timedelta(hours=1)
        self.exam.end_time = timezone.now() + timedelta(hours=2)
        self.exam.save(update_fields=["start_time", "end_time"])
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("exam_submit", args=[self.exam.id]),
            {"answer_text": "too early"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(ExamSubmission.objects.count(), 0)

    def test_other_teacher_cannot_grade_assignment(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        self.client.post(
            reverse("assignment_submit", args=[self.assignment.id]),
            {"answer_text": "ans"},
        )
        sub = AssignmentSubmission.objects.get(assignment=self.assignment, student=self.student)
        self.client.force_login(self.other_teacher)
        resp = self.client.get(reverse("teacher_grade_assignment", args=[sub.id]))
        self.assertEqual(resp.status_code, 404)

    def test_teacher_resource_delete_requires_post(self):
        resource = CourseResource.objects.create(
            course=self.course, title="R1", resource_type=CourseResource.ResourceType.DOCUMENT
        )
        self.client.force_login(self.teacher)
        get_resp = self.client.get(
            reverse("teacher_resource_delete", args=[resource.id])
        )
        self.assertEqual(get_resp.status_code, 405)
        self.assertTrue(CourseResource.objects.filter(id=resource.id).exists())
        post_resp = self.client.post(
            reverse("teacher_resource_delete", args=[resource.id])
        )
        self.assertEqual(post_resp.status_code, 302)
        self.assertFalse(CourseResource.objects.filter(id=resource.id).exists())


class ModelTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_course_creation(self):
        teacher = self._create_user_with_role("mt_teacher", UserProfile.Role.TEACHER)
        course = Course.objects.create(
            title="Model Course",
            teacher=teacher,
            description="d",
            category="TestCat",
            level=Course.Level.BEGINNER,
            is_published=True,
        )
        self.assertEqual(course.title, "Model Course")
        self.assertEqual(course.teacher_id, teacher.id)

    def test_lesson_ordering(self):
        teacher = self._create_user_with_role("mt_teacher2", UserProfile.Role.TEACHER)
        course = Course.objects.create(title="Order Course", teacher=teacher, is_published=True)
        l2 = Lesson.objects.create(course=course, title="Second", order=2)
        l1 = Lesson.objects.create(course=course, title="First", order=1)
        titles = list(course.lessons.values_list("title", flat=True))
        self.assertEqual(titles, ["First", "Second"])
        self.assertLess(l1.order, l2.order)

    def test_enrollment_unique_together(self):
        teacher = self._create_user_with_role("mt_teacher3", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("mt_student", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Enroll Course", teacher=teacher, is_published=True)
        Enrollment.objects.create(student=student, course=course)
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(student=student, course=course)

    def test_certificate_creation(self):
        teacher = self._create_user_with_role("mt_teacher4", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("mt_student2", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Cert Course", teacher=teacher, is_published=True)
        cert = Certificate.objects.create(
            student=student,
            course=course,
            certificate_id="CERT-TEST-001",
        )
        self.assertTrue(Certificate.objects.filter(certificate_id="CERT-TEST-001").exists())
        self.assertEqual(cert.student_id, student.id)

    def test_course_review_rating_range(self):
        teacher = self._create_user_with_role("mt_teacher5", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("mt_student3", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Review Course", teacher=teacher, is_published=True)
        bad = CourseReview(course=course, student=student, rating=6, comment="")
        with self.assertRaises(ValidationError):
            bad.full_clean()

    def test_discussion_like_count(self):
        teacher = self._create_user_with_role("mt_teacher6", UserProfile.Role.TEACHER)
        s1 = self._create_user_with_role("mt_stud_a", UserProfile.Role.STUDENT)
        s2 = self._create_user_with_role("mt_stud_b", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Disc Course", teacher=teacher, is_published=True)
        d = Discussion.objects.create(course=course, author=s1, content="hello")
        self.assertEqual(d.like_count(), 0)
        d.likes.add(s1, s2)
        self.assertEqual(d.like_count(), 2)

    def test_study_duration_display(self):
        teacher = self._create_user_with_role("mt_teacher7", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("mt_student4", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Dur Course", teacher=teacher, is_published=True)
        sd = StudyDuration.objects.create(
            student=student,
            course=course,
            date=date.today(),
            duration_seconds=125,
        )
        self.assertEqual(sd.duration_display, "2m05s")

    def test_video_progress_percent(self):
        teacher = self._create_user_with_role("mt_teacher8", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("mt_student5", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Vid Course", teacher=teacher, is_published=True)
        lesson = Lesson.objects.create(course=course, title="L", order=1)
        vp = VideoProgress.objects.create(
            student=student, lesson=lesson, current_time=50.0, duration=100.0
        )
        self.assertEqual(vp.percent, 50)

    def test_course_outline_hierarchy(self):
        teacher = self._create_user_with_role("mt_teacher9", UserProfile.Role.TEACHER)
        course = Course.objects.create(title="Outline Course", teacher=teacher, is_published=True)
        root = CourseOutline.objects.create(course=course, title="Root", order=1)
        child = CourseOutline.objects.create(
            course=course, parent=root, title="Child", order=1
        )
        self.assertIsNone(root.parent_id)
        self.assertEqual(child.parent_id, root.id)
        self.assertIn(child, root.children.all())

    def test_quiz_total_points(self):
        teacher = self._create_user_with_role("mt_teacher10", UserProfile.Role.TEACHER)
        course = Course.objects.create(title="Quiz Course", teacher=teacher, is_published=True)
        lesson = Lesson.objects.create(course=course, title="L", order=1)
        quiz = Quiz.objects.create(course=course, lesson=lesson, title="Q1")
        QuizQuestion.objects.create(
            quiz=quiz,
            content="Qa",
            option_a="A",
            option_b="B",
            option_c="",
            option_d="",
            correct_answer="A",
            points=5,
            order=1,
        )
        QuizQuestion.objects.create(
            quiz=quiz,
            content="Qb",
            option_a="A",
            option_b="B",
            option_c="",
            option_d="",
            correct_answer="B",
            points=10,
            order=2,
        )
        self.assertEqual(quiz.total_points(), 15)


class CourseListFilterTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.student = self._create_user_with_role("clf_student", UserProfile.Role.STUDENT)
        self.teacher = self._create_user_with_role("clf_teacher", UserProfile.Role.TEACHER)
        self.client.force_login(self.student)

    def test_course_list_search_by_title(self):
        Course.objects.create(
            title="UniqueSearchTokenXYZ",
            teacher=self.teacher,
            is_published=True,
        )
        resp = self.client.get(reverse("course_list"), {"q": "UniqueSearchTokenXYZ"})
        self.assertEqual(resp.status_code, 200)
        titles = [c.title for c in resp.context["courses"]]
        self.assertIn("UniqueSearchTokenXYZ", titles)

    def test_course_list_filter_by_category(self):
        Course.objects.create(
            title="Cat A",
            teacher=self.teacher,
            category="PythonData",
            is_published=True,
        )
        Course.objects.create(
            title="Cat B",
            teacher=self.teacher,
            category="Other",
            is_published=True,
        )
        resp = self.client.get(reverse("course_list"), {"category": "PythonData"})
        self.assertEqual(resp.status_code, 200)
        titles = {c.title for c in resp.context["courses"]}
        self.assertIn("Cat A", titles)
        self.assertNotIn("Cat B", titles)

    def test_course_list_filter_by_level(self):
        Course.objects.create(
            title="Lvl Low",
            teacher=self.teacher,
            level=Course.Level.BEGINNER,
            is_published=True,
        )
        Course.objects.create(
            title="Lvl High",
            teacher=self.teacher,
            level=Course.Level.ADVANCED,
            is_published=True,
        )
        resp = self.client.get(reverse("course_list"), {"level": Course.Level.BEGINNER})
        titles = {c.title for c in resp.context["courses"]}
        self.assertIn("Lvl Low", titles)
        self.assertNotIn("Lvl High", titles)

    def test_course_list_sort_by_rating(self):
        c_low = Course.objects.create(title="Rated Low", teacher=self.teacher, is_published=True)
        c_high = Course.objects.create(title="Rated High", teacher=self.teacher, is_published=True)
        rater = self._create_user_with_role("clf_rater_a", UserProfile.Role.STUDENT)
        rater_b = self._create_user_with_role("clf_rater_b", UserProfile.Role.STUDENT)
        CourseReview.objects.create(course=c_low, student=rater, rating=2, comment="")
        CourseReview.objects.create(course=c_high, student=rater_b, rating=5, comment="")
        resp = self.client.get(reverse("course_list"), {"sort": "rating"})
        self.assertEqual(resp.status_code, 200)
        courses = list(resp.context["courses"])
        idx_high = next(i for i, c in enumerate(courses) if c.title == "Rated High")
        idx_low = next(i for i, c in enumerate(courses) if c.title == "Rated Low")
        self.assertLess(idx_high, idx_low)

    def test_course_list_pagination(self):
        for i in range(9):
            Course.objects.create(
                title=f"Page Course {i}",
                teacher=self.teacher,
                is_published=True,
            )
        resp = self.client.get(reverse("course_list"), {"page": 2})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["page_obj"].has_previous())
        self.assertEqual(resp.context["page_obj"].number, 2)

    def test_course_list_only_enrolled(self):
        enrolled_c = Course.objects.create(
            title="Enrolled Only Me",
            teacher=self.teacher,
            is_published=True,
        )
        not_enrolled = Course.objects.create(
            title="Not Enrolled",
            teacher=self.teacher,
            is_published=True,
        )
        Enrollment.objects.create(student=self.student, course=enrolled_c)
        resp = self.client.get(reverse("course_list"), {"only_enrolled": "1"})
        self.assertEqual(resp.status_code, 200)
        titles = {c.title for c in resp.context["courses"]}
        self.assertIn("Enrolled Only Me", titles)
        self.assertNotIn("Not Enrolled", titles)


class EnrollmentFlowTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("ef_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("ef_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="EF Course",
            teacher=self.teacher,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(course=self.course, title="EF Lesson", order=1)

    def test_enroll_creates_enrollment(self):
        self.client.force_login(self.student)
        self.client.get(reverse("enroll_course", args=[self.course.id]))
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_enroll_duplicate_prevented(self):
        self.client.force_login(self.student)
        self.client.get(reverse("enroll_course", args=[self.course.id]))
        self.client.get(reverse("enroll_course", args=[self.course.id]))
        self.assertEqual(
            Enrollment.objects.filter(student=self.student, course=self.course).count(),
            1,
        )

    def test_unenrolled_cannot_access_lesson(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("lesson_mark_complete", args=[self.lesson.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(
            LessonProgress.objects.filter(student=self.student, lesson=self.lesson).exists()
        )

    def test_enrolled_can_complete_lesson(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        resp = self.client.get(reverse("lesson_mark_complete", args=[self.lesson.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(
            LessonProgress.objects.filter(student=self.student, lesson=self.lesson).exists()
        )


class DiscussionTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("dt_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("dt_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="DT Course",
            teacher=self.teacher,
            is_published=True,
        )
        Enrollment.objects.create(student=self.student, course=self.course)
        self.discussion = Discussion.objects.create(
            course=self.course,
            author=self.student,
            content="Root post",
        )

    def test_create_discussion(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("course_detail", args=[self.course.id]),
            {"form_type": "discussion", "content": "New thread body"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(
            Discussion.objects.filter(course=self.course, content="New thread body").exists()
        )

    def test_discussion_like_toggle(self):
        self.client.force_login(self.student)
        self.client.get(reverse("discussion_like", args=[self.discussion.id]))
        self.discussion.refresh_from_db()
        self.assertEqual(self.discussion.likes.count(), 1)
        self.client.get(reverse("discussion_like", args=[self.discussion.id]))
        self.discussion.refresh_from_db()
        self.assertEqual(self.discussion.likes.count(), 0)

    def test_discussion_pin_requires_teacher(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("discussion_toggle_pin", args=[self.discussion.id]),
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, "/")

    def test_discussion_essence_requires_teacher(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("discussion_toggle_essence", args=[self.discussion.id]),
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, "/")


class QuizTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("qz_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("qz_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="Quiz Course",
            teacher=self.teacher,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(course=self.course, title="L1", order=1)
        self.quiz = Quiz.objects.create(
            course=self.course,
            lesson=self.lesson,
            title="Chapter Quiz",
            pass_score=60,
        )
        self.q1 = QuizQuestion.objects.create(
            quiz=self.quiz,
            question_type=QuizQuestion.QuestionType.SINGLE,
            content="Pick A",
            option_a="Yes",
            option_b="No",
            option_c="",
            option_d="",
            correct_answer="A",
            points=10,
            order=1,
        )

    def test_teacher_create_quiz(self):
        self.client.force_login(self.teacher)
        resp = self.client.post(
            reverse("teacher_quiz_create", args=[self.course.id]),
            {
                "title": "Another Quiz",
                "description": "",
                "lesson": "",
                "time_limit": 0,
                "pass_score": 60,
                "is_published": "on",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Quiz.objects.filter(title="Another Quiz").exists())

    def test_student_take_quiz(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("student_quiz_take", args=[self.quiz.id]),
            {f"q_{self.q1.id}": "A"},
        )
        self.assertEqual(resp.status_code, 302)
        attempt = QuizAttempt.objects.get(quiz=self.quiz, student=self.student)
        self.assertEqual(attempt.score, 10)
        self.assertIsNotNone(attempt.finished_at)

    def test_wrong_questions_tracking(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        self.client.post(
            reverse("student_quiz_take", args=[self.quiz.id]),
            {f"q_{self.q1.id}": "B"},
        )
        wrong = QuizAnswerRecord.objects.filter(
            attempt__student=self.student, is_correct=False
        )
        self.assertEqual(wrong.count(), 1)
        resp = self.client.get(reverse("wrong_questions"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("wrong_records", resp.context)


class CertificateTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("ct_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("ct_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="Cert Flow",
            teacher=self.teacher,
            is_published=True,
        )

    def test_certificate_issued_on_completion(self):
        Lesson.objects.create(course=self.course, title="Only", order=1)
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        lesson = self.course.lessons.get()
        self.client.get(reverse("lesson_mark_complete", args=[lesson.id]))
        self.assertTrue(
            Certificate.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_certificate_not_issued_partial(self):
        Lesson.objects.create(course=self.course, title="L1", order=1)
        Lesson.objects.create(course=self.course, title="L2", order=2)
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        l1 = self.course.lessons.order_by("order").first()
        self.client.get(reverse("lesson_mark_complete", args=[l1.id]))
        self.assertFalse(
            Certificate.objects.filter(student=self.student, course=self.course).exists()
        )


class APITests(APITestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("api_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("api_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="API Course",
            teacher=self.teacher,
            is_published=True,
        )
        self.lesson = Lesson.objects.create(course=self.course, title="API Lesson", order=1)

    def test_api_course_list(self):
        self.client.force_login(self.student)
        url = reverse("api_course_list")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("results", resp.data)

    def test_api_course_detail(self):
        self.client.force_login(self.student)
        url = reverse("api_course_detail", args=[self.course.id])
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["title"], "API Course")

    def test_api_enrollment_create(self):
        self.client.force_login(self.student)
        url = reverse("api_enrollments")
        resp = self.client.post(url, {"course_id": self.course.id}, format="json")
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_api_lesson_complete(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        url = reverse("api_lesson_complete", args=[self.lesson.id])
        resp = self.client.post(url, {}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data.get("completed"))

    def test_api_certificate_list(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        Certificate.objects.create(
            student=self.student,
            course=self.course,
            certificate_id="API-CERT-1",
        )
        self.client.force_login(self.student)
        resp = self.client.get(reverse("api_certificates"))
        self.assertEqual(resp.status_code, 200)
        rows = resp.data["results"]
        ids = [row["certificate_id"] for row in rows]
        self.assertIn("API-CERT-1", ids)

    def test_api_discussion_create(self):
        self.client.force_login(self.student)
        url = reverse("api_discussions", args=[self.course.id])
        resp = self.client.post(url, {"content": "Hello API"}, format="json")
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(
            Discussion.objects.filter(course=self.course, content="Hello API").exists()
        )

    def test_api_review_create(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        self.client.force_login(self.student)
        url = reverse("api_reviews", args=[self.course.id])
        resp = self.client.post(
            url,
            {"rating": 5, "comment": "Great"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)

    def test_api_stats(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("api_stats"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("total_courses", resp.data)
        self.assertIn("total_enrollments", resp.data)

    def test_api_authentication_required(self):
        resp = self.client.get(reverse("api_course_list"))
        self.assertIn(resp.status_code, (401, 403))

    def test_api_teacher_permission(self):
        self.client.force_login(self.student)
        resp = self.client.post(
            reverse("api_course_list"),
            {"title": "Hacked", "description": "", "is_published": True},
            format="json",
        )
        self.assertEqual(resp.status_code, 403)


class CBVTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def setUp(self):
        self.teacher = self._create_user_with_role("cbv_teacher", UserProfile.Role.TEACHER)
        self.student = self._create_user_with_role("cbv_student", UserProfile.Role.STUDENT)
        self.course = Course.objects.create(
            title="CBV Listed",
            teacher=self.teacher,
            is_published=True,
        )

    def test_cbv_course_list(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("v2_course_list"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("courses", resp.context)

    def test_cbv_course_list_with_search(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("v2_course_list"), {"q": "CBV Listed"})
        self.assertEqual(resp.status_code, 200)
        titles = [c.title for c in resp.context["courses"]]
        self.assertIn("CBV Listed", titles)

    def test_cbv_learning_report(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("v2_learning_report"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("enrolled", resp.context)

    def test_cbv_teacher_course_create(self):
        self.client.force_login(self.teacher)
        resp = self.client.get(reverse("v2_teacher_course_create"))
        self.assertEqual(resp.status_code, 200)
        create_resp = self.client.post(
            reverse("v2_teacher_course_create"),
            {
                "title": "CBV New Course",
                "description": "d",
                "category": "X",
                "tags": "",
                "level": Course.Level.BEGINNER,
                "price": "0",
                "is_published": "on",
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        self.assertTrue(Course.objects.filter(title="CBV New Course").exists())


class CacheTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_home_popular_courses_cached(self):
        cache.clear()
        teacher = self._create_user_with_role("cache_teacher", UserProfile.Role.TEACHER)
        Course.objects.create(title="Popular One", teacher=teacher, is_published=True)
        self.client.get(reverse("home"))
        self.assertIsNotNone(cache.get("home_popular_courses"))


class CeleryTaskTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_send_notification_task(self):
        user = self._create_user_with_role("celery_u1", UserProfile.Role.STUDENT)
        send_notification_task(user.id, "T", "M", link="/x/")
        self.assertTrue(Notification.objects.filter(user=user, title="T").exists())

    @patch("courses.tasks.send_notification_task.delay")
    def test_try_issue_certificate_task(self, _mock_notify_delay):
        teacher = self._create_user_with_role("celery_t", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("celery_s", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="Celery Cert", teacher=teacher, is_published=True)
        lesson = Lesson.objects.create(course=course, title="L", order=1)
        Enrollment.objects.create(student=student, course=course)
        LessonProgress.objects.create(student=student, lesson=lesson)
        try_issue_certificate_task(student.id, course.id)
        self.assertTrue(
            Certificate.objects.filter(student=student, course=course).exists()
        )

    def test_check_achievements_task(self):
        student = self._create_user_with_role("celery_ach", UserProfile.Role.STUDENT)
        Achievement.objects.create(
            code="first_lesson",
            name="First",
            description="d",
            threshold=1,
        )
        teacher = self._create_user_with_role("celery_t2", UserProfile.Role.TEACHER)
        course = Course.objects.create(title="Ach Course", teacher=teacher, is_published=True)
        lesson = Lesson.objects.create(course=course, title="L", order=1)
        LessonProgress.objects.create(student=student, lesson=lesson)
        check_achievements_task(student.id)
        self.assertTrue(
            UserAchievement.objects.filter(
                user=student, achievement__code="first_lesson"
            ).exists()
        )
