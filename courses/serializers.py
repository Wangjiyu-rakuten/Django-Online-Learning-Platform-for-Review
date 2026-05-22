"""
REST Framework serializers for the courses app.
Provides JSON representations of core models for the RESTful API.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import (
    Course, Enrollment, Lesson, LessonProgress, Assignment, Exam,
    Quiz, QuizQuestion, CourseResource, Discussion, Announcement,
    Certificate, CourseReview, CheckIn, CheckInRecord,
    Poll, PollOption, StudyGroup, GroupTask,
)

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username"]


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["id", "title", "description", "order", "video", "attachment", "created_at"]


class CourseListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for course listings."""
    teacher = UserBriefSerializer(read_only=True)
    enrollment_count = serializers.IntegerField(read_only=True, default=0)
    avg_rating = serializers.FloatField(read_only=True, default=None)
    lesson_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Course
        fields = [
            "id", "title", "description", "category", "level", "tags",
            "price", "cover", "is_published", "teacher",
            "enrollment_count", "avg_rating", "lesson_count", "created_at",
        ]


class CourseDetailSerializer(serializers.ModelSerializer):
    """Full course detail with nested lessons."""
    teacher = UserBriefSerializer(read_only=True)
    lessons = LessonSerializer(many=True, read_only=True)
    enrollment_count = serializers.SerializerMethodField()
    avg_rating = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            "id", "title", "description", "category", "level", "tags",
            "price", "cover", "is_published", "teacher",
            "lessons", "enrollment_count", "avg_rating", "created_at",
        ]

    def get_enrollment_count(self, obj):
        return obj.enrollments.count()

    def get_avg_rating(self, obj):
        from django.db.models import Avg
        return obj.reviews.aggregate(avg=Avg("rating"))["avg"]


class EnrollmentSerializer(serializers.ModelSerializer):
    course = CourseListSerializer(read_only=True)
    course_id = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.filter(is_published=True),
        source="course", write_only=True,
    )

    class Meta:
        model = Enrollment
        fields = ["id", "course", "course_id", "created_at"]
        read_only_fields = ["id", "created_at"]


class LessonProgressSerializer(serializers.ModelSerializer):
    lesson_title = serializers.CharField(source="lesson.title", read_only=True)

    class Meta:
        model = LessonProgress
        fields = ["id", "lesson", "lesson_title", "completed_at"]


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = ["id", "title", "content", "is_pinned", "created_at"]


class DiscussionSerializer(serializers.ModelSerializer):
    author = UserBriefSerializer(read_only=True)
    like_count = serializers.IntegerField(read_only=True, default=0)
    reply_count = serializers.SerializerMethodField()

    class Meta:
        model = Discussion
        fields = [
            "id", "content", "author", "is_pinned", "is_essence",
            "like_count", "reply_count", "created_at",
        ]

    def get_reply_count(self, obj):
        return obj.replies.count()


class CourseReviewSerializer(serializers.ModelSerializer):
    student = UserBriefSerializer(read_only=True)

    class Meta:
        model = CourseReview
        fields = ["id", "student", "rating", "comment", "created_at"]


class CertificateSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Certificate
        fields = ["id", "course", "course_title", "certificate_id", "issued_at"]


class QuizQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuizQuestion
        fields = [
            "id", "question_type", "content",
            "option_a", "option_b", "option_c", "option_d",
            "points", "order",
        ]


class QuizSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()
    total_points = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = [
            "id", "title", "description", "time_limit", "pass_score",
            "is_published", "question_count", "total_points", "created_at",
        ]

    def get_question_count(self, obj):
        return obj.quiz_questions.count()

    def get_total_points(self, obj):
        return obj.total_points()


class CourseResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseResource
        fields = [
            "id", "title", "description", "resource_type",
            "file", "link", "download_count", "created_at",
        ]


class CheckInSerializer(serializers.ModelSerializer):
    checked_count = serializers.SerializerMethodField()

    class Meta:
        model = CheckIn
        fields = [
            "id", "title", "checkin_type", "is_active",
            "expire_minutes", "is_expired", "checked_count", "created_at",
        ]

    def get_checked_count(self, obj):
        return obj.records.count()


class PollOptionSerializer(serializers.ModelSerializer):
    vote_count = serializers.IntegerField(read_only=True, default=0)
    vote_percent = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = PollOption
        fields = ["id", "text", "order", "vote_count", "vote_percent"]


class PollSerializer(serializers.ModelSerializer):
    options = PollOptionSerializer(many=True, read_only=True)
    total_votes = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Poll
        fields = [
            "id", "title", "description", "poll_type",
            "is_anonymous", "allow_multiple", "is_active",
            "options", "total_votes", "created_at",
        ]


class StudyGroupSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()
    leader = UserBriefSerializer(read_only=True)

    class Meta:
        model = StudyGroup
        fields = ["id", "name", "leader", "member_count", "created_at"]

    def get_member_count(self, obj):
        return obj.members.count()
