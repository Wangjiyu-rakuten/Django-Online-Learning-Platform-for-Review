from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.urls import reverse

from courses.models import Assignment, AssignmentSubmission, Course
from .models import Notification, UserProfile

User = get_user_model()


class DashboardPermissionTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_student_dashboard_requires_student_role(self):
        teacher = self._create_user_with_role("teacher1", UserProfile.Role.TEACHER)
        self.client.force_login(teacher)

        response = self.client.get(reverse("student_dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/")

    def test_teacher_dashboard_requires_teacher_role(self):
        student = self._create_user_with_role("student1", UserProfile.Role.STUDENT)
        self.client.force_login(student)

        response = self.client.get(reverse("teacher_dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/")

    def test_student_dashboard_accessible_for_student(self):
        student = self._create_user_with_role("student2", UserProfile.Role.STUDENT)
        self.client.force_login(student)

        response = self.client.get(reverse("student_dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_teacher_dashboard_accessible_for_teacher(self):
        teacher = self._create_user_with_role("teacher2", UserProfile.Role.TEACHER)
        self.client.force_login(teacher)

        response = self.client.get(reverse("teacher_dashboard"))

        self.assertEqual(response.status_code, 200)

    def test_wrong_role_gets_specific_message(self):
        teacher = self._create_user_with_role("teacher_stu_dash", UserProfile.Role.TEACHER)
        self.client.force_login(teacher)
        response = self.client.get(reverse("student_dashboard"))
        self.assertEqual(response.status_code, 302)
        msgs = [m.message for m in get_messages(response.wsgi_request)]
        self.assertTrue(any("学生" in m for m in msgs))


class NotificationFeatureTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_notifications_filter_by_type(self):
        student = self._create_user_with_role("student3", UserProfile.Role.STUDENT)
        Notification.objects.create(user=student, title="新作业：A1")
        Notification.objects.create(user=student, title="新考试：E1")
        Notification.objects.create(user=student, title="系统维护提醒")
        self.client.force_login(student)

        response = self.client.get(reverse("notifications"), {"type": "assignment"})

        self.assertEqual(response.status_code, 200)
        notifications = list(response.context["notifications"])
        self.assertEqual(len(notifications), 1)
        self.assertIn("作业", notifications[0].title)

    def test_notifications_mark_all_read(self):
        student = self._create_user_with_role("student4", UserProfile.Role.STUDENT)
        Notification.objects.create(user=student, title="新作业：A1", is_read=False)
        Notification.objects.create(user=student, title="系统维护提醒", is_read=False)
        self.client.force_login(student)

        response = self.client.post(reverse("notifications"), {"action": "mark_all_read"})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            Notification.objects.filter(user=student, is_read=False).count(), 0
        )

    def test_learning_history_export_respects_kind_filter(self):
        teacher = self._create_user_with_role("teacher3", UserProfile.Role.TEACHER)
        student = self._create_user_with_role("student5", UserProfile.Role.STUDENT)
        course = Course.objects.create(title="C1", teacher=teacher, is_published=True)
        assignment = Assignment.objects.create(course=course, title="A1")
        AssignmentSubmission.objects.create(
            assignment=assignment, student=student, answer_text="ans"
        )
        self.client.force_login(student)

        response = self.client.get(
            reverse("learning_history_export_csv"), {"kind": "assignment"}
        )

        self.assertEqual(response.status_code, 200)
        csv_text = response.content.decode("utf-8")
        self.assertIn("作业提交", csv_text)
        self.assertNotIn("课时完成", csv_text.splitlines()[1:])


class SignupTests(TestCase):
    def test_student_signup_creates_profile(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "new_student_signup",
                "email": "stu@example.com",
                "password1": "complexpass123!",
                "password2": "complexpass123!",
                "role": UserProfile.Role.STUDENT,
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="new_student_signup")
        self.assertEqual(user.profile.role, UserProfile.Role.STUDENT)

    def test_teacher_signup_creates_profile(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "new_teacher_signup",
                "email": "tch@example.com",
                "password1": "complexpass456!",
                "password2": "complexpass456!",
                "role": UserProfile.Role.TEACHER,
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="new_teacher_signup")
        self.assertEqual(user.profile.role, UserProfile.Role.TEACHER)


class LoginTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_student_login_wrong_role_rejected(self):
        teacher = self._create_user_with_role("teacher_login_x", UserProfile.Role.TEACHER)
        response = self.client.post(
            reverse("student_login"),
            {"username": teacher.username, "password": "testpass123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "该账号不是学生账号", status_code=200
        )

    def test_teacher_login_wrong_role_rejected(self):
        student = self._create_user_with_role("student_login_x", UserProfile.Role.STUDENT)
        response = self.client.post(
            reverse("teacher_login"),
            {"username": student.username, "password": "testpass123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "该账号不是教师账号", status_code=200
        )


class ProfileTests(TestCase):
    def _create_user_with_role(self, username: str, role: str):
        user = User.objects.create_user(username=username, password="testpass123")
        UserProfile.objects.create(user=user, role=role)
        return user

    def test_account_settings_update(self):
        student = self._create_user_with_role("settings_user", UserProfile.Role.STUDENT)
        self.client.force_login(student)

        response = self.client.post(
            reverse("account_settings"),
            {
                "username": student.username,
                "first_name": "Updated",
                "last_name": "Name",
                "email": "updated@example.com",
                "bio": "Updated bio text",
            },
        )

        self.assertEqual(response.status_code, 302)
        student.refresh_from_db()
        self.assertEqual(student.first_name, "Updated")
        self.assertEqual(student.email, "updated@example.com")
        student.profile.refresh_from_db()
        self.assertEqual(student.profile.bio, "Updated bio text")
