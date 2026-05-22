from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    class Role(models.TextChoices):
        STUDENT = "student", "学生"
        TEACHER = "teacher", "教师"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
    )
    avatar = models.ImageField(
        "头像",
        upload_to="avatars/",
        blank=True,
        null=True,
    )
    bio = models.TextField("个人简介", blank=True, max_length=500)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.get_role_display()})"


class Notification(models.Model):
    """
    简单通知中心，用于提示学生有新作业/考试等。
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField("标题", max_length=200)
    message = models.TextField("内容", blank=True)
    link = models.CharField(
        "跳转链接",
        max_length=255,
        blank=True,
        help_text="点击通知后跳转的站内链接，例如 /courses/courses/1/。",
    )
    is_read = models.BooleanField("已读", default=False)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.user.username} - {self.title}"


