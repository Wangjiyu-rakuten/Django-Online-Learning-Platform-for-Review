from django.contrib import admin

from .models import (
    Achievement,
    Announcement,
    Assignment,
    AssignmentSubmission,
    Certificate,
    CheckIn,
    CheckInRecord,
    Course,
    CourseEvent,
    CourseFavorite,
    CourseQA,
    CourseResource,
    CourseReview,
    Discussion,
    Enrollment,
    Exam,
    ExamSubmission,
    GroupTask,
    GroupTaskSubmission,
    Lesson,
    LessonNote,
    LessonProgress,
    Message,
    Poll,
    PollOption,
    PollVote,
    QAAnswer,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudyGroup,
    StudyPlan,
    CourseOutline,
    StudyDuration,
    TaskPoint,
    TaskPointCompletion,
    UserAchievement,
    VideoProgress,
)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "teacher", "category", "price", "is_published", "created_at")
    list_filter = ("is_published", "category", "created_at")
    search_fields = ("title", "description", "teacher__username")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "order", "created_at")
    list_filter = ("course", "created_at")
    search_fields = ("title", "course__title")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "created_at")
    list_filter = ("created_at",)
    search_fields = ("student__username", "course__title")


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ("student", "lesson", "completed_at")
    list_filter = ("completed_at",)
    search_fields = ("student__username", "lesson__title")


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "due_date", "created_at")
    list_filter = ("due_date", "created_at")
    search_fields = ("title", "course__title")


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ("assignment", "student", "grade", "submitted_at")
    list_filter = ("submitted_at",)
    search_fields = ("assignment__title", "student__username")


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "start_time", "end_time", "created_at")
    list_filter = ("start_time", "end_time", "created_at")
    search_fields = ("title", "course__title")


@admin.register(ExamSubmission)
class ExamSubmissionAdmin(admin.ModelAdmin):
    list_display = ("exam", "student", "score", "submitted_at")
    list_filter = ("submitted_at",)
    search_fields = ("exam__title", "student__username")


@admin.register(CourseFavorite)
class CourseFavoriteAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "created_at")
    list_filter = ("created_at",)
    search_fields = ("student__username", "course__title")


@admin.register(CourseReview)
class CourseReviewAdmin(admin.ModelAdmin):
    list_display = ("course", "student", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("course__title", "student__username")


@admin.register(Discussion)
class DiscussionAdmin(admin.ModelAdmin):
    list_display = ("course", "author", "created_at")
    list_filter = ("created_at",)
    search_fields = ("course__title", "author__username", "content")


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "certificate_id", "issued_at")
    list_filter = ("issued_at",)
    search_fields = ("student__username", "course__title", "certificate_id")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "is_pinned", "created_at")
    list_filter = ("is_pinned", "created_at")
    search_fields = ("title", "course__title")


@admin.register(LessonNote)
class LessonNoteAdmin(admin.ModelAdmin):
    list_display = ("student", "lesson", "is_public", "updated_at")
    list_filter = ("is_public", "updated_at")
    search_fields = ("student__username", "lesson__title")


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ("student", "title", "weekly_lessons", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("student__username", "title")


@admin.register(CourseQA)
class CourseQAAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "author", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("title", "course__title", "author__username")


@admin.register(QAAnswer)
class QAAnswerAdmin(admin.ModelAdmin):
    list_display = ("question", "author", "is_accepted", "created_at")
    list_filter = ("is_accepted", "created_at")
    search_fields = ("question__title", "author__username")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("sender", "receiver", "subject", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("sender__username", "receiver__username", "subject")


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("icon", "name", "code", "category", "threshold")
    list_filter = ("category",)
    search_fields = ("name", "code")


@admin.register(UserAchievement)
class UserAchievementAdmin(admin.ModelAdmin):
    list_display = ("user", "achievement", "earned_at")
    list_filter = ("earned_at",)
    search_fields = ("user__username", "achievement__name")


@admin.register(CourseEvent)
class CourseEventAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "event_type", "start_time")
    list_filter = ("event_type", "start_time")
    search_fields = ("title", "course__title")


@admin.register(CheckIn)
class CheckInAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "checkin_type", "is_active", "created_at")
    list_filter = ("checkin_type", "is_active")


@admin.register(CheckInRecord)
class CheckInRecordAdmin(admin.ModelAdmin):
    list_display = ("checkin", "student", "checked_at")


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "is_published", "pass_score", "created_at")
    list_filter = ("is_published",)


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ("quiz", "question_type", "order", "points")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("quiz", "student", "score", "total", "finished_at")


@admin.register(CourseResource)
class CourseResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "resource_type", "download_count", "created_at")
    list_filter = ("resource_type",)


@admin.register(Poll)
class PollAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "poll_type", "is_active", "created_at")
    list_filter = ("poll_type", "is_active")


@admin.register(PollOption)
class PollOptionAdmin(admin.ModelAdmin):
    list_display = ("poll", "text", "order")


@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "course", "leader")


@admin.register(GroupTask)
class GroupTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "group", "due_date", "created_at")


@admin.register(GroupTaskSubmission)
class GroupTaskSubmissionAdmin(admin.ModelAdmin):
    list_display = ("task", "submitted_by", "score", "submitted_at")


@admin.register(TaskPoint)
class TaskPointAdmin(admin.ModelAdmin):
    list_display = ("lesson", "point_type", "title", "order")
    list_filter = ("point_type",)


@admin.register(TaskPointCompletion)
class TaskPointCompletionAdmin(admin.ModelAdmin):
    list_display = ("task_point", "student", "completed_at")


@admin.register(StudyDuration)
class StudyDurationAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "date", "duration_seconds")
    list_filter = ("date",)


@admin.register(VideoProgress)
class VideoProgressAdmin(admin.ModelAdmin):
    list_display = ("student", "lesson", "current_time", "duration", "updated_at")


@admin.register(CourseOutline)
class CourseOutlineAdmin(admin.ModelAdmin):
    list_display = ("course", "title", "parent", "order", "lesson")
    list_filter = ("course",)
