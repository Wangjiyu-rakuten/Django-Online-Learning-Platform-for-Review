"""
REST API URL configuration.
All endpoints are prefixed with /api/ in the root URLconf.
"""
from django.urls import path
from . import api_views

urlpatterns = [
    # Courses
    path("courses/", api_views.CourseListCreateAPIView.as_view(), name="api_course_list"),
    path("courses/<int:pk>/", api_views.CourseDetailAPIView.as_view(), name="api_course_detail"),
    path("courses/<int:course_id>/progress/", api_views.LessonProgressListAPIView.as_view(), name="api_lesson_progress"),
    path("courses/<int:course_id>/announcements/", api_views.AnnouncementListAPIView.as_view(), name="api_announcements"),
    path("courses/<int:course_id>/discussions/", api_views.DiscussionListCreateAPIView.as_view(), name="api_discussions"),
    path("courses/<int:course_id>/reviews/", api_views.CourseReviewListCreateAPIView.as_view(), name="api_reviews"),
    path("courses/<int:course_id>/quizzes/", api_views.QuizListAPIView.as_view(), name="api_quizzes"),
    path("courses/<int:course_id>/resources/", api_views.CourseResourceListAPIView.as_view(), name="api_resources"),
    path("courses/<int:course_id>/checkins/", api_views.CheckInListAPIView.as_view(), name="api_checkins"),
    path("courses/<int:course_id>/polls/", api_views.PollListAPIView.as_view(), name="api_polls"),
    # Enrollment
    path("enrollments/", api_views.EnrollmentListCreateAPIView.as_view(), name="api_enrollments"),
    # Lesson
    path("lessons/<int:lesson_id>/complete/", api_views.LessonCompleteAPIView.as_view(), name="api_lesson_complete"),
    # Certificates
    path("certificates/", api_views.CertificateListAPIView.as_view(), name="api_certificates"),
    # Check-in
    path("checkins/<int:checkin_id>/attend/", api_views.checkin_api, name="api_checkin_attend"),
    # Poll
    path("polls/<int:poll_id>/vote/", api_views.poll_vote_api, name="api_poll_vote"),
    # Stats
    path("stats/", api_views.platform_stats_api, name="api_stats"),
]
