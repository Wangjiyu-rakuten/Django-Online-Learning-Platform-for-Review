"""
Class-based views mirroring key function-based views.

These are intended to be wired at alternative URL patterns alongside the existing FBVs.
"""
import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Q, Sum
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import (
    CourseForm,
    CourseReviewForm,
    DiscussionForm,
    QuizForm,
)
from .mixins import (
    CourseOwnerMixin,
    StandardPaginationMixin,
    StudentRequiredMixin,
    TeacherRequiredMixin,
)
from .models import (
    AssignmentSubmission,
    Certificate,
    CheckInRecord,
    Course,
    CourseFavorite,
    CourseQA,
    CourseResource,
    CourseReview,
    Discussion,
    Enrollment,
    ExamSubmission,
    LessonProgress,
    LessonNote,
    Quiz,
    QuizAttempt,
    StudyDuration,
    StudyGroup,
    UserAchievement,
)

User = get_user_model()


class CourseListView(LoginRequiredMixin, StandardPaginationMixin, ListView):
    """CBV version of course listing with advanced search, filtering and sorting."""
    model = Course
    template_name = "courses/course_list.html"
    context_object_name = "courses"

    def get_queryset(self):
        qs = Course.objects.filter(is_published=True).select_related("teacher")
        q = self.request.GET.get("q", "").strip()
        category = self.request.GET.get("category", "").strip()
        level = self.request.GET.get("level", "").strip()
        price_filter = self.request.GET.get("price", "").strip()
        sort = self.request.GET.get("sort", "newest")

        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(description__icontains=q)
                | Q(teacher__username__icontains=q) | Q(tags__icontains=q)
            )
        if category:
            qs = qs.filter(category__icontains=category)
        if level:
            qs = qs.filter(level=level)
        if price_filter == "free":
            qs = qs.filter(Q(price__isnull=True) | Q(price=0))
        elif price_filter == "paid":
            qs = qs.filter(price__gt=0)

        qs = qs.annotate(
            avg_rating=Avg("reviews__rating"),
            enroll_count=Count("enrollments", distinct=True),
        )

        sort_map = {
            "oldest": "created_at", "title": "title",
            "rating": "-avg_rating", "popular": "-enroll_count",
        }
        qs = qs.order_by(sort_map.get(sort, "-created_at"))

        only_enrolled = self.request.GET.get("only_enrolled") == "1"
        only_favorite = self.request.GET.get("only_favorite") == "1"
        if only_enrolled:
            enrolled_ids = set(Enrollment.objects.filter(student=self.request.user).values_list("course_id", flat=True))
            qs = qs.filter(id__in=enrolled_ids)
        if only_favorite:
            fav_ids = set(CourseFavorite.objects.filter(student=self.request.user).values_list("course_id", flat=True))
            qs = qs.filter(id__in=fav_ids)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "enrolled_ids": set(Enrollment.objects.filter(student=self.request.user).values_list("course_id", flat=True)),
            "favorite_ids": set(CourseFavorite.objects.filter(student=self.request.user).values_list("course_id", flat=True)),
            "q": self.request.GET.get("q", ""),
            "current_category": self.request.GET.get("category", ""),
            "current_level": self.request.GET.get("level", ""),
            "current_price": self.request.GET.get("price", ""),
            "categories": Course.objects.exclude(category="").values_list("category", flat=True).distinct(),
            "levels": Course.Level.choices,
            "page_obj": ctx.get("page_obj"),
            "only_enrolled": self.request.GET.get("only_enrolled") == "1",
            "only_favorite": self.request.GET.get("only_favorite") == "1",
            "current_sort": self.request.GET.get("sort", "newest"),
        })
        return ctx


class CourseDetailView(LoginRequiredMixin, DetailView):
    """CBV version of course detail with discussion and review POST handling."""
    model = Course
    template_name = "courses/course_detail.html"
    context_object_name = "course"
    pk_url_kwarg = "course_id"
    http_method_names = ["get", "post", "head", "options"]

    def _extra_context(self, course, discussion_form=None, review_form=None):
        request = self.request
        lessons = course.lessons.all()
        assignments = list(course.assignments.all().prefetch_related("submissions"))
        exams = list(course.exams.all().prefetch_related("submissions"))
        enrolled = Enrollment.objects.filter(course=course, student=request.user).exists()
        completed_lesson_ids = set()
        completed_count = 0
        total_lessons = lessons.count()
        is_favorite = False
        user_review = None
        next_lesson = None
        now = timezone.now()
        if request.user.is_authenticated:
            completed_qs = LessonProgress.objects.filter(
                student=request.user, lesson__course=course
            ).values_list("lesson_id", flat=True)
            completed_lesson_ids = set(completed_qs)
            completed_count = len(completed_lesson_ids)
            is_favorite = CourseFavorite.objects.filter(
                student=request.user, course=course
            ).exists()
            if enrolled:
                user_review = CourseReview.objects.filter(
                    course=course, student=request.user
                ).first()

        for assignment in assignments:
            user_submission = None
            if request.user.is_authenticated:
                user_submission = next(
                    (
                        sub
                        for sub in assignment.submissions.all()
                        if sub.student_id == request.user.id
                    ),
                    None,
                )
            assignment.user_submission = user_submission
            if not enrolled:
                assignment.can_submit = False
                assignment.submit_status = "需先选课"
            elif assignment.due_date and assignment.due_date < now:
                assignment.can_submit = False
                assignment.submit_status = "已截止"
            elif user_submission:
                assignment.can_submit = True
                assignment.submit_status = "可重新提交"
            else:
                assignment.can_submit = True
                assignment.submit_status = "可提交"

        for exam in exams:
            user_submission = None
            if request.user.is_authenticated:
                user_submission = next(
                    (sub for sub in exam.submissions.all() if sub.student_id == request.user.id),
                    None,
                )
            exam.user_submission = user_submission
            if not enrolled:
                exam.can_submit = False
                exam.submit_status = "需先选课"
            elif exam.start_time and now < exam.start_time:
                exam.can_submit = False
                exam.submit_status = "未开始"
            elif exam.end_time and now > exam.end_time:
                exam.can_submit = False
                exam.submit_status = "已结束"
            elif user_submission:
                exam.can_submit = True
                exam.submit_status = "可重新提交"
            else:
                exam.can_submit = True
                exam.submit_status = "可提交"

        if enrolled and total_lessons:
            for lesson in lessons:
                if lesson.id not in completed_lesson_ids:
                    next_lesson = lesson
                    break

        rating_stats = course.reviews.aggregate(avg=Avg("rating"))
        avg_rating = rating_stats["avg"]
        reviews_count = course.reviews.count()

        discussions = course.discussions.filter(parent__isnull=True).select_related("author").prefetch_related("replies__author")
        if discussion_form is None:
            discussion_form = DiscussionForm()
        if review_form is None:
            review_form = CourseReviewForm(instance=user_review)

        announcements = course.announcements.all()[:5]
        recent_questions = course.questions.select_related("author").prefetch_related("answers")[:5]
        enrollment_count = course.enrollments.count()
        quizzes = course.quizzes.filter(is_published=True)
        resources = course.resources.all()
        polls = course.polls.filter(is_active=True)
        active_checkins = course.checkins.filter(is_active=True)
        my_groups = []
        if enrolled:
            my_groups = StudyGroup.objects.filter(course=course, members=request.user)

        return {
            "lessons": lessons,
            "assignments": assignments,
            "exams": exams,
            "enrolled": enrolled,
            "completed_lesson_ids": completed_lesson_ids,
            "completed_count": completed_count,
            "total_lessons": total_lessons,
            "is_favorite": is_favorite,
            "next_lesson": next_lesson,
            "avg_rating": avg_rating,
            "reviews_count": reviews_count,
            "enrollment_count": enrollment_count,
            "user_review": user_review,
            "discussions": discussions,
            "discussion_form": discussion_form,
            "review_form": review_form,
            "announcements": announcements,
            "recent_questions": recent_questions,
            "quizzes": quizzes,
            "resources": resources,
            "polls": polls,
            "active_checkins": active_checkins,
            "my_groups": my_groups,
        }

    def get_context_data(self, **kwargs):
        discussion_form = kwargs.pop("discussion_form", None)
        review_form = kwargs.pop("review_form", None)
        context = super().get_context_data(**kwargs)
        context.update(self._extra_context(self.object, discussion_form=discussion_form, review_form=review_form))
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        course = self.object
        enrolled = Enrollment.objects.filter(course=course, student=request.user).exists()
        user_review = None
        if enrolled:
            user_review = CourseReview.objects.filter(course=course, student=request.user).first()

        discussion_form = DiscussionForm()
        review_form = CourseReviewForm(instance=user_review)

        form_type = request.POST.get("form_type")
        if form_type == "discussion":
            discussion_form = DiscussionForm(request.POST)
            if discussion_form.is_valid() and enrolled:
                discussion = discussion_form.save(commit=False)
                discussion.course = course
                discussion.author = request.user
                parent_id = request.POST.get("parent_id")
                if parent_id:
                    discussion.parent_id = int(parent_id)
                discussion.save()
                return redirect("course_detail", course_id=course.id)
        elif form_type == "review" and enrolled:
            review_form = CourseReviewForm(request.POST, instance=user_review)
            if review_form.is_valid():
                review = review_form.save(commit=False)
                review.course = course
                review.student = request.user
                review.save()
                return redirect("course_detail", course_id=course.id)

        return self.render_to_response(
            self.get_context_data(
                object=course,
                discussion_form=discussion_form,
                review_form=review_form,
            )
        )


class TeacherCourseCreateView(TeacherRequiredMixin, CreateView):
    """CBV for teachers to create a new course."""
    model = Course
    form_class = CourseForm
    template_name = "courses/teacher_course_form.html"
    extra_context = {"page_title": "创建课程"}

    def form_valid(self, form):
        course = form.save(commit=False)
        course.teacher = self.request.user
        course.save()
        return HttpResponseRedirect(reverse("teacher_course_list"))


class TeacherCourseUpdateView(TeacherRequiredMixin, UpdateView):
    """CBV for teachers to edit their own course."""
    model = Course
    form_class = CourseForm
    template_name = "courses/teacher_course_form.html"
    context_object_name = "course"
    pk_url_kwarg = "course_id"

    def get_queryset(self):
        return Course.objects.filter(teacher=self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "编辑课程"
        return ctx

    def form_valid(self, form):
        form.save()
        return HttpResponseRedirect(
            reverse("teacher_course_detail", kwargs={"course_id": self.object.id})
        )


class TeacherQuizCreateView(TeacherRequiredMixin, CourseOwnerMixin, CreateView):
    """CBV for creating a chapter quiz scoped to a course owned by the teacher."""
    model = Quiz
    form_class = QuizForm
    template_name = "courses/teacher_quiz_form.html"

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["lesson"].queryset = self.get_course().lessons.all()
        return form

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "创建章节测验"
        return ctx

    def form_valid(self, form):
        quiz = form.save(commit=False)
        quiz.course = self.get_course()
        quiz.save()
        messages.success(self.request, "测验已创建，请添加题目。")
        return HttpResponseRedirect(reverse("teacher_quiz_questions", kwargs={"quiz_id": quiz.id}))


class CourseResourceListView(LoginRequiredMixin, ListView):
    """Lists downloadable resources for a single course."""
    model = CourseResource
    template_name = "courses/course_resources.html"
    context_object_name = "resources"

    def get_queryset(self):
        self.course = get_object_or_404(Course.objects.select_related("teacher"), id=self.kwargs["course_id"])
        return CourseResource.objects.filter(course=self.course)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["course"] = self.course
        return ctx


class StudentLearningReportView(StudentRequiredMixin, TemplateView):
    """Student-facing learning statistics and progress report."""
    template_name = "courses/learning_report.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        student = self.request.user

        enrolled = Enrollment.objects.filter(student=student).count()
        completed_lessons = LessonProgress.objects.filter(student=student).count()
        certs = Certificate.objects.filter(student=student).count()
        achievements_earned = UserAchievement.objects.filter(user=student).count()
        discussions_count = Discussion.objects.filter(author=student).count()
        questions_count = CourseQA.objects.filter(author=student).count()
        notes_count = LessonNote.objects.filter(student=student).count()

        quiz_attempts = QuizAttempt.objects.filter(student=student, finished_at__isnull=False)
        quiz_count = quiz_attempts.count()
        quiz_avg = quiz_attempts.aggregate(avg=Avg("score"))["avg"] or 0
        quiz_pass_count = sum(1 for a in quiz_attempts if a.passed)

        assignment_subs = AssignmentSubmission.objects.filter(student=student)
        assignment_count = assignment_subs.count()
        assignment_avg = assignment_subs.filter(grade__isnull=False).aggregate(avg=Avg("grade"))["avg"]

        exam_subs = ExamSubmission.objects.filter(student=student)
        exam_count = exam_subs.count()
        exam_avg = exam_subs.filter(score__isnull=False).aggregate(avg=Avg("score"))["avg"]

        checkin_count = CheckInRecord.objects.filter(student=student).count()

        now = timezone.now()
        chart_labels = []
        chart_data = []
        for i in range(29, -1, -1):
            day = (now - timedelta(days=i)).date()
            chart_labels.append(day.strftime("%m-%d"))
            chart_data.append(LessonProgress.objects.filter(student=student, completed_at__date=day).count())

        course_progress = []
        for enroll in Enrollment.objects.filter(student=student).select_related("course"):
            total = enroll.course.lessons.count()
            done = LessonProgress.objects.filter(student=student, lesson__course=enroll.course).count()
            course_progress.append({
                "title": enroll.course.title,
                "total": total,
                "done": done,
                "percent": int(done / total * 100) if total else 0,
            })

        ctx.update({
            "enrolled": enrolled,
            "completed_lessons": completed_lessons,
            "certs": certs,
            "achievements_earned": achievements_earned,
            "discussions_count": discussions_count,
            "questions_count": questions_count,
            "notes_count": notes_count,
            "quiz_count": quiz_count,
            "quiz_avg": quiz_avg,
            "quiz_pass_count": quiz_pass_count,
            "assignment_count": assignment_count,
            "assignment_avg": assignment_avg,
            "exam_count": exam_count,
            "exam_avg": exam_avg,
            "checkin_count": checkin_count,
            "chart_labels": json.dumps(chart_labels),
            "chart_data": json.dumps(chart_data),
            "course_progress": course_progress,
        })
        return ctx


class LeaderboardView(LoginRequiredMixin, TemplateView):
    """Course leaderboard by composite score (assignments, exams, lesson progress)."""
    template_name = "courses/leaderboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        course = get_object_or_404(Course, id=self.kwargs["course_id"])
        enrolled_students = User.objects.filter(enrollments__course=course).distinct()
        total_lessons = course.lessons.count()

        board = []
        for student in enrolled_students:
            completed = LessonProgress.objects.filter(
                student=student, lesson__course=course
            ).count()
            a_avg = AssignmentSubmission.objects.filter(
                assignment__course=course, student=student, grade__isnull=False
            ).aggregate(avg=Avg("grade"))["avg"] or 0
            e_avg = ExamSubmission.objects.filter(
                exam__course=course, student=student, score__isnull=False
            ).aggregate(avg=Avg("score"))["avg"] or 0
            progress = int(completed / total_lessons * 100) if total_lessons else 0
            board.append({
                "student": student,
                "completed": completed,
                "progress": progress,
                "assignment_avg": a_avg,
                "exam_avg": e_avg,
                "score": float(a_avg) + float(e_avg) + progress,
            })
        board.sort(key=lambda x: x["score"], reverse=True)
        for i, item in enumerate(board):
            item["rank"] = i + 1

        ctx["course"] = course
        ctx["board"] = board
        return ctx


class StudyDurationRankingView(LoginRequiredMixin, TemplateView):
    """Ranking of study duration, optionally scoped to one course."""
    template_name = "courses/study_duration_ranking.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        course_id = self.kwargs.get("course_id")
        if course_id:
            course = get_object_or_404(Course, id=course_id)
            ranking = (
                StudyDuration.objects.filter(course=course)
                .values("student__username", "student__id")
                .annotate(total=Sum("duration_seconds"))
                .order_by("-total")[:50]
            )
            title = f"《{course.title}》学习时长排行"
        else:
            course = None
            ranking = (
                StudyDuration.objects.all()
                .values("student__username", "student__id")
                .annotate(total=Sum("duration_seconds"))
                .order_by("-total")[:50]
            )
            title = "全站学习时长排行"

        for r in ranking:
            total = r["total"]
            h, remainder = divmod(total, 3600)
            m, _ = divmod(remainder, 60)
            r["display"] = f"{h}h{m:02d}m" if h else f"{m}m"

        ctx["ranking"] = ranking
        ctx["course"] = course
        ctx["title"] = title
        return ctx
