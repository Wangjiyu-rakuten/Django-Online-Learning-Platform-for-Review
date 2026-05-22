from django.urls import path

from . import views

urlpatterns = [
    # 公共首页
    path("", views.home, name="home"),
    # 学生端课程列表与详情
    path("courses/", views.course_list, name="course_list"),
    path("courses/<int:course_id>/", views.course_detail, name="course_detail"),
    path("courses/<int:course_id>/enroll/", views.enroll_course, name="enroll_course"),
    path("courses/<int:course_id>/favorite/", views.favorite_toggle, name="favorite_toggle"),
    path("my-courses/", views.my_courses, name="my_courses"),
    # 学生提交作业 / 考试 / 标记课时完成
    path("assignments/<int:assignment_id>/submit/", views.assignment_submit, name="assignment_submit"),
    path("exams/<int:exam_id>/submit/", views.exam_submit, name="exam_submit"),
    path("lessons/<int:lesson_id>/complete/", views.lesson_mark_complete, name="lesson_mark_complete"),
    path("my-certificates/", views.my_certificates, name="my_certificates"),
    # 学习笔记
    path("lessons/<int:lesson_id>/notes/", views.lesson_notes, name="lesson_notes"),
    path("my-notes/", views.my_notes, name="my_notes"),
    # 学习计划
    path("study-plans/", views.study_plans, name="study_plans"),
    path("study-plans/create/", views.study_plan_create, name="study_plan_create"),
    path("study-plans/<int:plan_id>/edit/", views.study_plan_edit, name="study_plan_edit"),
    path("study-plans/<int:plan_id>/delete/", views.study_plan_delete, name="study_plan_delete"),
    # 课程问答
    path("courses/<int:course_id>/qa/", views.course_qa_list, name="course_qa_list"),
    path("courses/<int:course_id>/qa/ask/", views.course_qa_create, name="course_qa_create"),
    path("qa/<int:question_id>/", views.course_qa_detail, name="course_qa_detail"),
    # 站内私信
    path("inbox/", views.inbox, name="inbox"),
    path("inbox/<int:message_id>/", views.message_detail, name="message_detail"),
    path("inbox/compose/", views.message_compose, name="message_compose"),
    path("inbox/compose/<int:receiver_id>/", views.message_compose, name="message_compose_to"),
    # 排行榜与成就
    path("courses/<int:course_id>/leaderboard/", views.leaderboard, name="leaderboard"),
    path("achievements/", views.achievements_view, name="achievements"),
    # 课程日历
    path("calendar/", views.course_calendar, name="course_calendar"),
    # 教师端课程管理与批改
    path("teacher/courses/", views.teacher_course_list, name="teacher_course_list"),
    path("teacher/courses/create/", views.teacher_course_create, name="teacher_course_create"),
    path("teacher/courses/<int:course_id>/edit/", views.teacher_course_edit, name="teacher_course_edit"),
    path("teacher/courses/<int:course_id>/", views.teacher_course_detail, name="teacher_course_detail"),
    path("teacher/courses/<int:course_id>/lessons/add/", views.teacher_lesson_add, name="teacher_lesson_add"),
    path("teacher/lessons/<int:lesson_id>/edit/", views.teacher_lesson_edit, name="teacher_lesson_edit"),
    path("teacher/lessons/<int:lesson_id>/delete/", views.teacher_lesson_delete, name="teacher_lesson_delete"),
    path("teacher/courses/<int:course_id>/assignments/add/", views.teacher_assignment_create, name="teacher_assignment_create"),
    path("teacher/assignments/<int:assignment_id>/edit/", views.teacher_assignment_edit, name="teacher_assignment_edit"),
    path("teacher/assignments/<int:assignment_id>/delete/", views.teacher_assignment_delete, name="teacher_assignment_delete"),
    path("teacher/courses/<int:course_id>/exams/add/", views.teacher_exam_create, name="teacher_exam_create"),
    path("teacher/exams/<int:exam_id>/edit/", views.teacher_exam_edit, name="teacher_exam_edit"),
    path("teacher/exams/<int:exam_id>/delete/", views.teacher_exam_delete, name="teacher_exam_delete"),
    path("teacher/courses/<int:course_id>/export-grades/", views.teacher_export_grades, name="teacher_export_grades"),
    path("teacher/assignments/<int:assignment_id>/submissions/", views.teacher_assignment_submissions, name="teacher_assignment_submissions"),
    path("teacher/assignments/submissions/<int:submission_id>/grade/", views.teacher_grade_assignment, name="teacher_grade_assignment"),
    path("teacher/exams/<int:exam_id>/submissions/", views.teacher_exam_submissions, name="teacher_exam_submissions"),
    path("teacher/exams/submissions/<int:submission_id>/grade/", views.teacher_grade_exam, name="teacher_grade_exam"),
    # 教师公告
    path("teacher/courses/<int:course_id>/announcements/add/", views.teacher_announcement_create, name="teacher_announcement_create"),
    path("teacher/announcements/<int:announcement_id>/edit/", views.teacher_announcement_edit, name="teacher_announcement_edit"),
    path("teacher/announcements/<int:announcement_id>/delete/", views.teacher_announcement_delete, name="teacher_announcement_delete"),
    # 教师日历事件
    path("teacher/courses/<int:course_id>/events/add/", views.teacher_event_create, name="teacher_event_create"),
    # 教师数据分析
    path("teacher/courses/<int:course_id>/analytics/", views.teacher_analytics, name="teacher_analytics"),
    # 课堂签到
    path("teacher/courses/<int:course_id>/checkin/create/", views.teacher_checkin_create, name="teacher_checkin_create"),
    path("teacher/checkin/<int:checkin_id>/", views.teacher_checkin_detail, name="teacher_checkin_detail"),
    path("teacher/checkin/<int:checkin_id>/close/", views.teacher_checkin_close, name="teacher_checkin_close"),
    path("checkin/<int:checkin_id>/", views.student_checkin, name="student_checkin"),
    # 章节测验
    path("teacher/courses/<int:course_id>/quiz/create/", views.teacher_quiz_create, name="teacher_quiz_create"),
    path("teacher/quiz/<int:quiz_id>/questions/", views.teacher_quiz_questions, name="teacher_quiz_questions"),
    path("teacher/quiz/<int:quiz_id>/results/", views.teacher_quiz_results, name="teacher_quiz_results"),
    path("quiz/<int:quiz_id>/take/", views.student_quiz_take, name="student_quiz_take"),
    path("quiz/result/<int:attempt_id>/", views.student_quiz_result, name="student_quiz_result"),
    path("wrong-questions/", views.student_wrong_questions, name="wrong_questions"),
    # 课程资源库
    path("teacher/courses/<int:course_id>/resources/add/", views.teacher_resource_add, name="teacher_resource_add"),
    path("teacher/resources/<int:resource_id>/delete/", views.teacher_resource_delete, name="teacher_resource_delete"),
    path("courses/<int:course_id>/resources/", views.course_resources, name="course_resources"),
    path("resources/<int:resource_id>/download/", views.resource_download, name="resource_download"),
    # 投票/问卷
    path("teacher/courses/<int:course_id>/poll/create/", views.teacher_poll_create, name="teacher_poll_create"),
    path("teacher/poll/<int:poll_id>/close/", views.teacher_poll_close, name="teacher_poll_close"),
    path("poll/<int:poll_id>/", views.poll_detail, name="poll_detail"),
    # 小组学习
    path("teacher/courses/<int:course_id>/groups/", views.teacher_groups_manage, name="teacher_groups_manage"),
    path("teacher/groups/<int:group_id>/task/create/", views.teacher_group_task_create, name="teacher_group_task_create"),
    path("groups/<int:group_id>/", views.student_group_detail, name="student_group_detail"),
    path("group-tasks/<int:task_id>/submit/", views.student_group_task_submit, name="student_group_task_submit"),
    # 学习报告
    path("learning-report/", views.student_learning_report, name="learning_report"),
    # 任务面板
    path("courses/<int:course_id>/tasks/", views.course_task_panel, name="course_task_panel"),
    path("task-point/<int:point_id>/complete/", views.task_point_complete, name="task_point_complete"),
    # 讨论增强
    path("discussion/<int:discussion_id>/like/", views.discussion_like, name="discussion_like"),
    path("discussion/<int:discussion_id>/pin/", views.discussion_toggle_pin, name="discussion_toggle_pin"),
    path("discussion/<int:discussion_id>/essence/", views.discussion_toggle_essence, name="discussion_toggle_essence"),
    # 视频断点/学习时长
    path("lessons/<int:lesson_id>/video-progress/", views.video_progress_save, name="video_progress_save"),
    # 小组任务批改
    path("teacher/group-tasks/<int:task_id>/submissions/", views.teacher_group_task_submissions, name="teacher_group_task_submissions"),
    path("teacher/group-submissions/<int:submission_id>/grade/", views.teacher_grade_group_task, name="teacher_grade_group_task"),
    # 课程大纲
    path("teacher/courses/<int:course_id>/outline/", views.teacher_outline_manage, name="teacher_outline_manage"),
    path("teacher/outline/<int:node_id>/delete/", views.teacher_outline_delete, name="teacher_outline_delete"),
    path("courses/<int:course_id>/outline/", views.course_outline, name="course_outline"),
    # 学习时长排行
    path("study-ranking/", views.study_duration_ranking, name="study_duration_ranking"),
    path("study-ranking/<int:course_id>/", views.study_duration_ranking, name="study_duration_ranking_course"),
    # 推荐课程
    path("recommended/", views.recommended_courses, name="recommended_courses"),
]
