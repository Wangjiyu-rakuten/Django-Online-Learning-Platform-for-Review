from django.conf import settings
from django.db import models


class Course(models.Model):
    """
    课程
    由教师创建，学生可以选课、观看回放、提交作业和考试。
    """

    title = models.CharField("课程标题", max_length=200)
    description = models.TextField("课程介绍", blank=True)
    category = models.CharField("课程分类", max_length=100, blank=True)
    tags = models.CharField(
        "课程标签",
        max_length=200,
        blank=True,
        help_text="用逗号分隔，例如：数学, 高一, 竞赛",
    )
    cover = models.ImageField(
        "封面图片",
        upload_to="course_covers/",
        blank=True,
        null=True,
        help_text="推荐尺寸 800x450，留空使用默认封面。",
    )
    price = models.DecimalField(
        "价格（元）",
        max_digits=8,
        decimal_places=2,
        default=0,
        help_text="0 表示免费课程",
    )
    is_published = models.BooleanField("是否上架", default=True)

    class Level(models.TextChoices):
        BEGINNER = "beginner", "入门"
        INTERMEDIATE = "intermediate", "进阶"
        ADVANCED = "advanced", "高级"

    level = models.CharField(
        "难度",
        max_length=20,
        choices=Level.choices,
        blank=True,
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teaching_courses",
        verbose_name="授课教师",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Enrollment(models.Model):
    """
    学生选课记录
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "course")

    def __str__(self) -> str:
        return f"{self.student.username} -> {self.course.title}"


class Lesson(models.Model):
    """
    课程回放 / 课时
    支持上传视频文件和附带资料文件。
    """

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lessons",
        verbose_name="所属课程",
    )
    title = models.CharField("课时标题", max_length=200)
    description = models.TextField("说明", blank=True)
    video = models.FileField(
        "视频文件",
        upload_to="videos/",
        blank=True,
        null=True,
        help_text="可上传 mp4 等视频文件用于课程回放。",
    )
    attachment = models.FileField(
        "课件 / 附件",
        upload_to="lesson_files/",
        blank=True,
        null=True,
    )
    order = models.PositiveIntegerField("排序", default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.title}"


class LessonProgress(models.Model):
    """
    学生课时完成记录（学习进度）
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lesson_progresses",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="progresses",
    )
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "lesson")
        ordering = ["-completed_at"]

    def __str__(self) -> str:
        return f"{self.student.username} - {self.lesson}"


class Discussion(models.Model):
    """
    课程讨论（简单版），挂在课程下，可选关联具体课时。
    """

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="discussions",
        verbose_name="所属课程",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="discussions",
        blank=True,
        null=True,
        verbose_name="关联课时（可选）",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="discussions",
        verbose_name="发表人",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        related_name="replies",
        blank=True,
        null=True,
        verbose_name="回复的讨论",
    )
    content = models.TextField("内容")
    is_pinned = models.BooleanField("置顶", default=False)
    is_essence = models.BooleanField("精华", default=False)
    likes = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="liked_discussions", blank=True, verbose_name="点赞",
    )
    created_at = models.DateTimeField("发布时间", auto_now_add=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.author.username}: {self.content[:20]}"

    def like_count(self):
        return self.likes.count()

class Assignment(models.Model):
    """
    作业发布
    """

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="assignments",
        verbose_name="所属课程",
    )
    title = models.CharField("作业标题", max_length=200)
    description = models.TextField("作业说明", blank=True)
    attachment = models.FileField(
        "作业附件",
        upload_to="assignments/",
        blank=True,
        null=True,
    )
    due_date = models.DateTimeField("截止时间", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.title}"


class AssignmentSubmission(models.Model):
    """
    学生作业提交
    """

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name="submissions",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assignment_submissions",
    )
    file = models.FileField(
        "作业文件",
        upload_to="assignment_submissions/",
        blank=True,
        null=True,
    )
    answer_text = models.TextField("文字答案", blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    grade = models.DecimalField(
        "成绩",
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )
    feedback = models.TextField("教师评语", blank=True)

    class Meta:
        unique_together = ("assignment", "student")
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"{self.assignment.title} - {self.student.username}"


class Exam(models.Model):
    """
    考试发布
    可附加试卷文件或说明。
    """

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="exams",
        verbose_name="所属课程",
    )
    title = models.CharField("考试标题", max_length=200)
    description = models.TextField("考试说明", blank=True)
    paper = models.FileField(
        "试卷文件",
        upload_to="exams/",
        blank=True,
        null=True,
    )
    start_time = models.DateTimeField("开始时间", blank=True, null=True)
    end_time = models.DateTimeField("结束时间", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.title}"


class ExamSubmission(models.Model):
    """
    学生考试提交
    """

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="submissions",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_submissions",
    )
    file = models.FileField(
        "答卷文件",
        upload_to="exam_submissions/",
        blank=True,
        null=True,
    )
    answer_text = models.TextField("文字答案", blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    score = models.DecimalField(
        "分数",
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )
    feedback = models.TextField("教师评语", blank=True)

    class Meta:
        unique_together = ("exam", "student")
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"{self.exam.title} - {self.student.username}"


class CourseFavorite(models.Model):
    """
    学生收藏课程
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorite_courses",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    created_at = models.DateTimeField("收藏时间", auto_now_add=True)

    class Meta:
        unique_together = ("student", "course")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.student.username} ❤ {self.course.title}"


class Certificate(models.Model):
    """
    课程结业证书：学生完成所有课时后自动颁发。
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="certificates",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="certificates",
    )
    issued_at = models.DateTimeField("颁发时间", auto_now_add=True)
    certificate_id = models.CharField(
        "证书编号",
        max_length=64,
        unique=True,
    )

    class Meta:
        unique_together = ("student", "course")
        ordering = ["-issued_at"]

    def __str__(self) -> str:
        return f"{self.student.username} - {self.course.title} ({self.certificate_id})"


class CourseReview(models.Model):
    """
    学生对整门课程的评分与评价
    """

    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="课程",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="course_reviews",
        verbose_name="学生",
    )
    rating = models.PositiveSmallIntegerField("评分（1-5）", choices=RATING_CHOICES)
    comment = models.TextField("评价内容", blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        unique_together = ("course", "student")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.student.username} ({self.rating})"


class Announcement(models.Model):
    """课程公告：教师发布，已选课学生自动收到通知。"""

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="announcements",
        verbose_name="所属课程",
    )
    title = models.CharField("公告标题", max_length=200)
    content = models.TextField("公告内容")
    is_pinned = models.BooleanField("置顶", default=False)
    created_at = models.DateTimeField("发布时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.title}"


class LessonNote(models.Model):
    """学习笔记：学生对课时的笔记，可设为私密或公开。"""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lesson_notes",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="notes",
        verbose_name="关联课时",
    )
    content = models.TextField("笔记内容")
    is_public = models.BooleanField("公开笔记", default=False, help_text="公开后其他学生可以看到")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.student.username} - {self.lesson.title}"


class StudyPlan(models.Model):
    """学习计划：学生设定周学习目标并追踪完成情况。"""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_plans",
    )
    title = models.CharField("计划名称", max_length=200)
    description = models.TextField("计划描述", blank=True)
    weekly_hours = models.PositiveSmallIntegerField("每周学习小时目标", default=5)
    weekly_lessons = models.PositiveSmallIntegerField("每周课时完成目标", default=3)
    start_date = models.DateField("开始日期")
    end_date = models.DateField("结束日期")
    is_active = models.BooleanField("启用中", default=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.student.username} - {self.title}"


class CourseQA(models.Model):
    """课程问答：结构化的师生问答，区分问题与回答。"""

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="所属课程",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="questions",
        blank=True,
        null=True,
        verbose_name="关联课时",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="course_questions",
    )
    title = models.CharField("问题标题", max_length=200)
    content = models.TextField("问题描述")
    is_resolved = models.BooleanField("已解决", default=False)
    created_at = models.DateTimeField("提问时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[Q] {self.title}"


class QAAnswer(models.Model):
    """问题回答"""

    question = models.ForeignKey(
        CourseQA,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="所属问题",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="qa_answers",
    )
    content = models.TextField("回答内容")
    is_accepted = models.BooleanField("采纳为最佳回答", default=False)
    created_at = models.DateTimeField("回答时间", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"[A] {self.question.title} - {self.author.username}"


class Message(models.Model):
    """站内私信"""

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
        verbose_name="发送者",
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_messages",
        verbose_name="接收者",
    )
    subject = models.CharField("主题", max_length=200)
    content = models.TextField("内容")
    is_read = models.BooleanField("已读", default=False)
    created_at = models.DateTimeField("发送时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.sender.username} -> {self.receiver.username}: {self.subject}"


class Achievement(models.Model):
    """成就/勋章定义"""

    class Category(models.TextChoices):
        LEARNING = "learning", "学习达人"
        SOCIAL = "social", "社交达人"
        PERFECT = "perfect", "完美主义"

    code = models.CharField("成就代码", max_length=50, unique=True)
    name = models.CharField("成就名称", max_length=100)
    description = models.CharField("成就描述", max_length=300)
    icon = models.CharField("图标", max_length=10, default="🏅")
    category = models.CharField("分类", max_length=20, choices=Category.choices, default=Category.LEARNING)
    threshold = models.PositiveIntegerField("达成条件阈值", default=1, help_text="如完成课时数、发帖数等")

    class Meta:
        ordering = ["category", "threshold"]

    def __str__(self) -> str:
        return f"{self.icon} {self.name}"


class UserAchievement(models.Model):
    """用户已获成就"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="achievements",
    )
    achievement = models.ForeignKey(
        Achievement,
        on_delete=models.CASCADE,
        related_name="holders",
    )
    earned_at = models.DateTimeField("获得时间", auto_now_add=True)

    class Meta:
        unique_together = ("user", "achievement")
        ordering = ["-earned_at"]

    def __str__(self) -> str:
        return f"{self.user.username} - {self.achievement.name}"


class CourseEvent(models.Model):
    """课程日历事件"""

    class EventType(models.TextChoices):
        ASSIGNMENT = "assignment", "作业截止"
        EXAM = "exam", "考试"
        LIVE = "live", "直播课"
        OTHER = "other", "其他"

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="所属课程",
    )
    title = models.CharField("事件标题", max_length=200)
    description = models.TextField("说明", blank=True)
    event_type = models.CharField("事件类型", max_length=20, choices=EventType.choices, default=EventType.OTHER)
    start_time = models.DateTimeField("开始时间")
    end_time = models.DateTimeField("结束时间", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_time"]

    def __str__(self) -> str:
        return f"{self.course.title} - {self.title}"


# ======================== 学习通风格功能 ========================


class CheckIn(models.Model):
    """课堂签到：教师发起，学生限时签到。"""

    class CheckInType(models.TextChoices):
        NORMAL = "normal", "普通签到"
        GESTURE = "gesture", "手势签到"
        CODE = "code", "口令签到"

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="checkins", verbose_name="所属课程",
    )
    title = models.CharField("签到标题", max_length=200, default="课堂签到")
    checkin_type = models.CharField("签到方式", max_length=20, choices=CheckInType.choices, default=CheckInType.NORMAL)
    code = models.CharField("签到口令", max_length=20, blank=True, help_text="口令签到时需要")
    is_active = models.BooleanField("是否进行中", default=True)
    expire_minutes = models.PositiveSmallIntegerField("有效时长（分钟）", default=5)
    created_at = models.DateTimeField("发起时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    @property
    def is_expired(self):
        from django.utils import timezone as tz
        from datetime import timedelta
        return tz.now() > self.created_at + timedelta(minutes=self.expire_minutes)


class CheckInRecord(models.Model):
    """签到记录"""

    checkin = models.ForeignKey(CheckIn, on_delete=models.CASCADE, related_name="records")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="checkin_records")
    checked_at = models.DateTimeField("签到时间", auto_now_add=True)

    class Meta:
        unique_together = ("checkin", "student")
        ordering = ["-checked_at"]

    def __str__(self):
        return f"{self.student.username} @ {self.checkin.title}"


class Quiz(models.Model):
    """章节测验（在线选择题/判断题自动评分）"""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="quizzes", verbose_name="所属课程",
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="quizzes",
        blank=True, null=True, verbose_name="关联课时",
    )
    title = models.CharField("测验标题", max_length=200)
    description = models.TextField("说明", blank=True)
    time_limit = models.PositiveSmallIntegerField("时限（分钟）", default=0, help_text="0 表示不限时")
    pass_score = models.PositiveSmallIntegerField("及格分", default=60)
    is_published = models.BooleanField("已发布", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    def total_points(self):
        return sum(q.points for q in self.quiz_questions.all())


class QuizQuestion(models.Model):
    """测验题目"""

    class QuestionType(models.TextChoices):
        SINGLE = "single", "单选题"
        MULTIPLE = "multiple", "多选题"
        TRUE_FALSE = "truefalse", "判断题"

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="quiz_questions")
    question_type = models.CharField("题型", max_length=20, choices=QuestionType.choices, default=QuestionType.SINGLE)
    content = models.TextField("题目内容")
    option_a = models.CharField("选项A", max_length=500)
    option_b = models.CharField("选项B", max_length=500)
    option_c = models.CharField("选项C", max_length=500, blank=True)
    option_d = models.CharField("选项D", max_length=500, blank=True)
    correct_answer = models.CharField(
        "正确答案", max_length=10,
        help_text="单选/判断填一个字母(A/B/C/D)，多选填多个(如AB, ACD)",
    )
    points = models.PositiveSmallIntegerField("分值", default=5)
    order = models.PositiveIntegerField("排序", default=1)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"Q{self.order}: {self.content[:30]}"


class QuizAttempt(models.Model):
    """学生答题记录"""

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts")
    score = models.PositiveSmallIntegerField("得分", default=0)
    total = models.PositiveSmallIntegerField("总分", default=0)
    started_at = models.DateTimeField("开始时间", auto_now_add=True)
    finished_at = models.DateTimeField("完成时间", blank=True, null=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.student.username} - {self.quiz.title}: {self.score}/{self.total}"

    @property
    def passed(self):
        return self.total > 0 and (self.score / self.total * 100) >= self.quiz.pass_score


class QuizAnswerRecord(models.Model):
    """单题作答记录（用于错题分析）"""

    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE)
    user_answer = models.CharField("学生作答", max_length=10)
    is_correct = models.BooleanField("是否正确", default=False)

    class Meta:
        unique_together = ("attempt", "question")


class CourseResource(models.Model):
    """课程资源库：教师上传课件/文档供学生下载。"""

    class ResourceType(models.TextChoices):
        DOCUMENT = "document", "文档"
        SLIDES = "slides", "课件"
        VIDEO = "video", "视频"
        LINK = "link", "外部链接"
        OTHER = "other", "其他"

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="resources", verbose_name="所属课程",
    )
    title = models.CharField("资源名称", max_length=200)
    description = models.TextField("资源描述", blank=True)
    resource_type = models.CharField("资源类型", max_length=20, choices=ResourceType.choices, default=ResourceType.DOCUMENT)
    file = models.FileField("文件", upload_to="course_resources/", blank=True, null=True)
    link = models.URLField("外部链接", blank=True)
    download_count = models.PositiveIntegerField("下载次数", default=0)
    created_at = models.DateTimeField("上传时间", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Poll(models.Model):
    """投票/问卷"""

    class PollType(models.TextChoices):
        VOTE = "vote", "投票"
        SURVEY = "survey", "问卷"

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="polls", verbose_name="所属课程",
    )
    title = models.CharField("标题", max_length=200)
    description = models.TextField("说明", blank=True)
    poll_type = models.CharField("类型", max_length=20, choices=PollType.choices, default=PollType.VOTE)
    is_anonymous = models.BooleanField("匿名", default=False)
    allow_multiple = models.BooleanField("允许多选", default=False)
    is_active = models.BooleanField("进行中", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    def total_votes(self):
        return PollVote.objects.filter(option__poll=self).count()


class PollOption(models.Model):
    """投票选项"""

    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options")
    text = models.CharField("选项内容", max_length=300)
    order = models.PositiveIntegerField("排序", default=1)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.text

    def vote_count(self):
        return self.votes.count()

    def vote_percent(self):
        total = self.poll.total_votes()
        if total == 0:
            return 0
        return int(self.votes.count() / total * 100)


class PollVote(models.Model):
    """投票记录"""

    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, related_name="votes")
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="poll_votes")
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-voted_at"]

    def __str__(self):
        return f"{self.voter.username} -> {self.option.text}"


class StudyGroup(models.Model):
    """学习小组"""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="study_groups", verbose_name="所属课程",
    )
    name = models.CharField("小组名称", max_length=100)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="study_groups_membership", blank=True, verbose_name="组员",
    )
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        blank=True, null=True, related_name="led_groups", verbose_name="组长",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.course.title} - {self.name}"


class GroupTask(models.Model):
    """小组任务"""

    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField("任务标题", max_length=200)
    description = models.TextField("任务说明", blank=True)
    due_date = models.DateTimeField("截止时间", blank=True, null=True)
    attachment = models.FileField("附件", upload_to="group_tasks/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.group.name} - {self.title}"


class GroupTaskSubmission(models.Model):
    """小组任务提交"""

    task = models.ForeignKey(GroupTask, on_delete=models.CASCADE, related_name="submissions")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file = models.FileField("提交文件", upload_to="group_submissions/", blank=True, null=True)
    content = models.TextField("提交内容", blank=True)
    score = models.DecimalField("评分", max_digits=5, decimal_places=2, blank=True, null=True)
    feedback = models.TextField("教师反馈", blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.task.title} - {self.submitted_by.username}"


class TaskPoint(models.Model):
    """学习通式任务点追踪：每课时包含若干任务点（看视频、下载课件、章节测验等）。"""

    class PointType(models.TextChoices):
        VIDEO = "video", "观看视频"
        MATERIAL = "material", "下载课件"
        QUIZ = "quiz", "章节测验"
        LESSON = "lesson", "完成课时"

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="task_points", verbose_name="所属课时",
    )
    point_type = models.CharField("任务类型", max_length=20, choices=PointType.choices)
    title = models.CharField("任务描述", max_length=200)
    order = models.PositiveIntegerField("排序", default=1)

    class Meta:
        ordering = ["lesson__order", "order"]
        unique_together = ("lesson", "point_type")

    def __str__(self):
        return f"{self.lesson.title} - {self.title}"


class TaskPointCompletion(models.Model):
    """学生完成任务点记录。"""

    task_point = models.ForeignKey(TaskPoint, on_delete=models.CASCADE, related_name="completions")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_completions")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("task_point", "student")

    def __str__(self):
        return f"{self.student.username} - {self.task_point.title}"


class StudyDuration(models.Model):
    """学习时长记录：按天统计每个学生在每门课上的学习时长（秒）。"""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_durations",
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="study_durations",
    )
    date = models.DateField("日期")
    duration_seconds = models.PositiveIntegerField("学习时长（秒）", default=0)

    class Meta:
        unique_together = ("student", "course", "date")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.student.username} - {self.course.title} - {self.date}"

    @property
    def duration_display(self):
        m, s = divmod(self.duration_seconds, 60)
        h, m = divmod(m, 60)
        if h:
            return f"{h}h{m:02d}m"
        return f"{m}m{s:02d}s"


class VideoProgress(models.Model):
    """视频断点续播记录。"""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="video_progresses",
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="video_progresses",
    )
    current_time = models.FloatField("当前播放位置（秒）", default=0)
    duration = models.FloatField("视频总时长（秒）", default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "lesson")

    def __str__(self):
        return f"{self.student.username} - {self.lesson.title} @ {self.current_time:.0f}s"

    @property
    def percent(self):
        if self.duration > 0:
            return min(int(self.current_time / self.duration * 100), 100)
        return 0


class CourseOutline(models.Model):
    """课程大纲/知识图谱节点。"""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="outline_nodes", verbose_name="所属课程",
    )
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, related_name="children",
        blank=True, null=True, verbose_name="上级节点",
    )
    title = models.CharField("节点标题", max_length=200)
    description = models.TextField("说明", blank=True)
    lesson = models.ForeignKey(
        Lesson, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="outline_nodes", verbose_name="关联课时",
    )
    order = models.PositiveIntegerField("排序", default=1)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.course.title} - {self.title}"

