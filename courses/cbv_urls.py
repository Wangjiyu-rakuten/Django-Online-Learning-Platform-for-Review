"""
CBV URL patterns — demonstrates Class-Based Views with Mixins.
Mounted under /v2/ prefix to coexist with existing FBV routes.
"""
from django.urls import path

from .views_cbv import (
    CourseListView, CourseDetailView,
    TeacherCourseCreateView, TeacherCourseUpdateView,
    TeacherQuizCreateView, CourseResourceListView,
    StudentLearningReportView, LeaderboardView,
    StudyDurationRankingView,
)

urlpatterns = [
    path("courses/", CourseListView.as_view(), name="v2_course_list"),
    path("courses/<int:pk>/", CourseDetailView.as_view(), name="v2_course_detail"),
    path("teacher/courses/create/", TeacherCourseCreateView.as_view(), name="v2_teacher_course_create"),
    path("teacher/courses/<int:pk>/edit/", TeacherCourseUpdateView.as_view(), name="v2_teacher_course_edit"),
    path("teacher/courses/<int:course_id>/quiz/create/", TeacherQuizCreateView.as_view(), name="v2_teacher_quiz_create"),
    path("courses/<int:course_id>/resources/", CourseResourceListView.as_view(), name="v2_course_resources"),
    path("learning-report/", StudentLearningReportView.as_view(), name="v2_learning_report"),
    path("courses/<int:course_id>/leaderboard/", LeaderboardView.as_view(), name="v2_leaderboard"),
    path("study-ranking/", StudyDurationRankingView.as_view(), name="v2_study_ranking"),
    path("study-ranking/<int:course_id>/", StudyDurationRankingView.as_view(), name="v2_study_ranking_course"),
]
