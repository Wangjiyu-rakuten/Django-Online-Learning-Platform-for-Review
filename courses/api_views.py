"""
RESTful API views using Django REST Framework.
Provides JSON endpoints for core platform functionality, enabling
front-end separation (SPA / mobile apps).
"""
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from .models import (
    Course, Enrollment, Lesson, LessonProgress, Announcement,
    Discussion, CourseReview, Certificate, Quiz, CourseResource,
    CheckIn, CheckInRecord, Poll, PollVote, PollOption,
)
from .serializers import (
    CourseListSerializer, CourseDetailSerializer, EnrollmentSerializer,
    LessonProgressSerializer, AnnouncementSerializer, DiscussionSerializer,
    CourseReviewSerializer, CertificateSerializer, QuizSerializer,
    CourseResourceSerializer, CheckInSerializer, PollSerializer,
)


class IsTeacher(permissions.BasePermission):
    """Allow only users with teacher role."""
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return profile is not None and profile.role == "teacher"


class IsStudent(permissions.BasePermission):
    """Allow only users with student role."""
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return profile is not None and profile.role == "student"


class CourseListCreateAPIView(generics.ListCreateAPIView):
    """
    GET  /api/courses/        — paginated course list with search & filters
    POST /api/courses/        — create course (teacher only)
    """
    serializer_class = CourseListSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "description", "teacher__username", "tags"]
    filterset_fields = ["category", "level", "is_published"]
    ordering_fields = ["created_at", "title"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return (
            Course.objects.filter(is_published=True)
            .select_related("teacher")
            .annotate(
                enrollment_count=Count("enrollments", distinct=True),
                avg_rating=Avg("reviews__rating"),
                lesson_count=Count("lessons", distinct=True),
            )
        )

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated(), IsTeacher()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(teacher=self.request.user)


class CourseDetailAPIView(generics.RetrieveAPIView):
    """GET /api/courses/<id>/ — full course detail with lessons."""
    serializer_class = CourseDetailSerializer
    queryset = Course.objects.filter(is_published=True).select_related("teacher")
    permission_classes = [permissions.IsAuthenticated]


class EnrollmentListCreateAPIView(generics.ListCreateAPIView):
    """
    GET  /api/enrollments/    — list user's enrollments
    POST /api/enrollments/    — enroll in a course
    """
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def get_queryset(self):
        return Enrollment.objects.filter(student=self.request.user).select_related("course__teacher")

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class LessonProgressListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/progress/ — lesson progress for current user."""
    serializer_class = LessonProgressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return LessonProgress.objects.filter(
            student=self.request.user,
            lesson__course_id=self.kwargs["course_id"],
        ).select_related("lesson")


class LessonCompleteAPIView(APIView):
    """POST /api/lessons/<lesson_id>/complete/ — mark lesson as complete."""
    permission_classes = [permissions.IsAuthenticated, IsStudent]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(Lesson, id=lesson_id)
        if not Enrollment.objects.filter(course=lesson.course, student=request.user).exists():
            return Response({"detail": "Not enrolled."}, status=status.HTTP_403_FORBIDDEN)
        _, created = LessonProgress.objects.get_or_create(student=request.user, lesson=lesson)
        return Response({"completed": True, "created": created})


class AnnouncementListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/announcements/"""
    serializer_class = AnnouncementSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Announcement.objects.filter(course_id=self.kwargs["course_id"])


class DiscussionListCreateAPIView(generics.ListCreateAPIView):
    """
    GET  /api/courses/<course_id>/discussions/
    POST /api/courses/<course_id>/discussions/
    """
    serializer_class = DiscussionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Discussion.objects.filter(
                course_id=self.kwargs["course_id"], parent__isnull=True,
            )
            .select_related("author")
            .annotate(like_count=Count("likes"))
        )

    def perform_create(self, serializer):
        course = get_object_or_404(Course, id=self.kwargs["course_id"])
        serializer.save(course=course, author=self.request.user)


class CourseReviewListCreateAPIView(generics.ListCreateAPIView):
    """
    GET  /api/courses/<course_id>/reviews/
    POST /api/courses/<course_id>/reviews/
    """
    serializer_class = CourseReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CourseReview.objects.filter(
            course_id=self.kwargs["course_id"],
        ).select_related("student")

    def perform_create(self, serializer):
        course = get_object_or_404(Course, id=self.kwargs["course_id"])
        serializer.save(course=course, student=self.request.user)


class CertificateListAPIView(generics.ListAPIView):
    """GET /api/certificates/ — current user's certificates."""
    serializer_class = CertificateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Certificate.objects.filter(student=self.request.user).select_related("course")


class QuizListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/quizzes/"""
    serializer_class = QuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Quiz.objects.filter(course_id=self.kwargs["course_id"], is_published=True)


class CourseResourceListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/resources/"""
    serializer_class = CourseResourceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CourseResource.objects.filter(course_id=self.kwargs["course_id"])


class CheckInListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/checkins/"""
    serializer_class = CheckInSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CheckIn.objects.filter(course_id=self.kwargs["course_id"])


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def checkin_api(request, checkin_id):
    """POST /api/checkins/<id>/attend/ — student checks in."""
    ci = get_object_or_404(CheckIn, id=checkin_id)
    if not ci.is_active or ci.is_expired:
        return Response({"detail": "Checkin expired or closed."}, status=status.HTTP_400_BAD_REQUEST)
    if CheckInRecord.objects.filter(checkin=ci, student=request.user).exists():
        return Response({"detail": "Already checked in."}, status=status.HTTP_400_BAD_REQUEST)
    if ci.checkin_type == "code":
        code = request.data.get("code", "")
        if code != ci.code:
            return Response({"detail": "Wrong code."}, status=status.HTTP_400_BAD_REQUEST)
    CheckInRecord.objects.create(checkin=ci, student=request.user)
    return Response({"detail": "Checked in successfully."})


class PollListAPIView(generics.ListAPIView):
    """GET /api/courses/<course_id>/polls/"""
    serializer_class = PollSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Poll.objects.filter(course_id=self.kwargs["course_id"]).prefetch_related("options")


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated, IsStudent])
def poll_vote_api(request, poll_id):
    """POST /api/polls/<id>/vote/ — cast a vote."""
    poll = get_object_or_404(Poll, id=poll_id)
    if not poll.is_active:
        return Response({"detail": "Poll closed."}, status=status.HTTP_400_BAD_REQUEST)
    if PollVote.objects.filter(option__poll=poll, voter=request.user).exists():
        return Response({"detail": "Already voted."}, status=status.HTTP_400_BAD_REQUEST)
    option_ids = request.data.get("options", [])
    if not option_ids:
        return Response({"detail": "No options selected."}, status=status.HTTP_400_BAD_REQUEST)
    if not poll.allow_multiple and len(option_ids) > 1:
        return Response({"detail": "Single choice only."}, status=status.HTTP_400_BAD_REQUEST)
    for oid in option_ids:
        option = PollOption.objects.filter(id=oid, poll=poll).first()
        if option:
            PollVote.objects.create(option=option, voter=request.user)
    return Response({"detail": "Vote recorded."})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def platform_stats_api(request):
    """GET /api/stats/ — platform-wide statistics."""
    from .models import Course, Enrollment, Lesson
    from django.contrib.auth import get_user_model
    User = get_user_model()
    return Response({
        "total_courses": Course.objects.filter(is_published=True).count(),
        "total_students": User.objects.filter(profile__role="student").count(),
        "total_teachers": User.objects.filter(profile__role="teacher").count(),
        "total_lessons": Lesson.objects.count(),
        "total_enrollments": Enrollment.objects.count(),
    })
