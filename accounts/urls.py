from django.urls import path

from . import views

urlpatterns = [
    # 学生入口
    path("student/login/", views.StudentLoginView.as_view(), name="student_login"),
    path("student/dashboard/", views.student_dashboard, name="student_dashboard"),
    path(
        "student/history/",
        views.learning_history,
        name="learning_history",
    ),
    path(
        "student/history/export/",
        views.learning_history_export_csv,
        name="learning_history_export_csv",
    ),
    # 教师入口
    path("teacher/login/", views.TeacherLoginView.as_view(), name="teacher_login"),
    path("teacher/dashboard/", views.teacher_dashboard, name="teacher_dashboard"),
    # 通知中心
    path("notifications/", views.notifications, name="notifications"),
    # 账户设置
    path("account/settings/", views.account_settings, name="account_settings"),
    # 共用退出登录
    path("logout/", views.user_logout, name="logout"),
    # 注册
    path("signup/", views.signup, name="signup"),
]




