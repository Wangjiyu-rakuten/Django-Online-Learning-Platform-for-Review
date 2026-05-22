"""
一键生成毕业设计答辩用的演示数据。

生成内容：
- 2 个教师、10 个学生（含 UserProfile 角色）
- 5 门课程（覆盖不同分类/难度/价格/上下架）
- 每门课程：4-6 个课时、1-2 个作业、1 个考试、1 条公告、1 条课程事件
- 学生选课、学习进度（部分学生完成全部课时并自动颁发证书）
- 作业/考试提交（部分已批改、部分未批）
- 课程评分、收藏、笔记、问答与采纳回答
- 通知、私信
- 自动复用已有 Achievement 数据并授予部分学生

使用方式：
    python manage.py seed_demo               # 幂等执行（已存在则跳过）
    python manage.py seed_demo --reset       # 先清掉旧的演示数据再生成
    python manage.py seed_demo --password xx # 指定演示账号统一密码（默认 demo1234）

演示账号（密码统一为 --password 指定值，默认 demo1234）：
    教师：teacher1 / teacher2
    学生：student1 ... student10
"""

from __future__ import annotations

import hashlib
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Notification, UserProfile
from courses.models import (
    Achievement,
    Announcement,
    Assignment,
    AssignmentSubmission,
    Certificate,
    Course,
    CourseEvent,
    CourseFavorite,
    CourseQA,
    CourseReview,
    Enrollment,
    Exam,
    ExamSubmission,
    Lesson,
    LessonNote,
    LessonProgress,
    Message,
    QAAnswer,
    UserAchievement,
)


User = get_user_model()

DEMO_USERNAME_PREFIX = ("teacher", "student")  # 用于 --reset 时识别演示账号

TEACHERS = [
    {
        "username": "teacher1",
        "first_name": "张",
        "last_name": "老师",
        "email": "teacher1@demo.local",
        "bio": "高校计算机学院讲师，主讲 Python 与 Web 开发。",
    },
    {
        "username": "teacher2",
        "first_name": "李",
        "last_name": "老师",
        "email": "teacher2@demo.local",
        "bio": "数据分析方向讲师，关注机器学习与可视化。",
    },
]

STUDENT_FIRST_NAMES = ["小明", "小红", "小刚", "小丽", "小华", "小强", "小芳", "小杰", "小燕", "小磊"]

COURSES = [
    {
        "title": "Python 编程入门",
        "category": "编程",
        "tags": "Python, 入门, 基础",
        "level": Course.Level.BEGINNER,
        "price": Decimal("0.00"),
        "is_published": True,
        "teacher_idx": 0,
        "description": "从零基础开始系统学习 Python，包括语法、数据结构、函数、面向对象与文件操作等。",
    },
    {
        "title": "Django Web 开发实战",
        "category": "Web 开发",
        "tags": "Django, Web, 全栈",
        "level": Course.Level.INTERMEDIATE,
        "price": Decimal("99.00"),
        "is_published": True,
        "teacher_idx": 0,
        "description": "通过实战项目掌握 Django 的模型、视图、模板、表单、认证与 REST API 开发。",
    },
    {
        "title": "数据结构与算法",
        "category": "计算机基础",
        "tags": "算法, 数据结构, 面试",
        "level": Course.Level.INTERMEDIATE,
        "price": Decimal("0.00"),
        "is_published": True,
        "teacher_idx": 0,
        "description": "覆盖常见数据结构与经典算法，配套 LeetCode 风格习题与答疑。",
    },
    {
        "title": "数据分析基础（Pandas + Matplotlib）",
        "category": "数据分析",
        "tags": "数据分析, Pandas, 可视化",
        "level": Course.Level.BEGINNER,
        "price": Decimal("49.00"),
        "is_published": True,
        "teacher_idx": 1,
        "description": "围绕实际业务数据，讲解 Pandas 数据清洗、聚合分析与可视化呈现。",
    },
    {
        "title": "机器学习入门（即将上线）",
        "category": "机器学习",
        "tags": "机器学习, 入门, 算法",
        "level": Course.Level.ADVANCED,
        "price": Decimal("199.00"),
        "is_published": False,
        "teacher_idx": 1,
        "description": "覆盖机器学习常用算法、特征工程与模型评估，含 scikit-learn 实战项目。",
    },
]

LESSON_TEMPLATES = {
    "Python 编程入门": [
        "课程导学与环境搭建",
        "变量、数据类型与运算符",
        "条件语句与循环",
        "函数与模块",
        "列表、字典与集合",
        "文件读写与异常处理",
    ],
    "Django Web 开发实战": [
        "Django 框架概览",
        "模型层与 ORM",
        "视图与路由",
        "模板与表单",
        "用户认证与权限",
        "REST API 开发",
    ],
    "数据结构与算法": [
        "复杂度分析",
        "数组与链表",
        "栈、队列与哈希表",
        "树与二叉树",
        "排序算法",
    ],
    "数据分析基础（Pandas + Matplotlib）": [
        "数据分析工作流总览",
        "Pandas 基础与数据加载",
        "数据清洗与缺失值处理",
        "分组聚合与透视表",
        "Matplotlib 可视化",
    ],
    "机器学习入门（即将上线）": [
        "机器学习概念与数学基础",
        "线性回归与逻辑回归",
        "决策树与集成学习",
        "聚类与降维",
    ],
}

ASSIGNMENT_TEMPLATES = {
    "Python 编程入门": [
        ("基础语法练习", "完成 10 道关于变量、循环、函数的小题，并提交代码。"),
        ("文件处理小项目", "实现一个简单的文本统计工具，统计单词频次。"),
    ],
    "Django Web 开发实战": [
        ("博客系统设计", "设计一个简易博客的数据模型，并提交 ER 图说明。"),
    ],
    "数据结构与算法": [
        ("链表反转", "实现单链表的反转，并附时间复杂度分析。"),
        ("常见排序对比", "实现冒泡、选择、快排，并比较运行时间。"),
    ],
    "数据分析基础（Pandas + Matplotlib）": [
        ("销售数据清洗", "对给定 CSV 销售数据进行清洗与基本分析。"),
    ],
    "机器学习入门（即将上线）": [
        ("回归模型实践", "用 scikit-learn 训练一个线性回归模型并评估 R²。"),
    ],
}

EXAM_TEMPLATES = {
    "Python 编程入门": ("Python 入门期中测验", "覆盖语法、数据结构与函数等内容。"),
    "Django Web 开发实战": ("Django 阶段考试", "考察 ORM、视图、模板与认证。"),
    "数据结构与算法": ("数据结构与算法综合测试", "包含选择题与代码题。"),
    "数据分析基础（Pandas + Matplotlib）": ("数据分析综合实践", "完成一份小型分析报告。"),
    "机器学习入门（即将上线）": ("机器学习基础测验", "理论 + 简单代码。"),
}

REVIEW_COMMENTS = [
    "讲得很清楚，适合入门。",
    "课程节奏合适，作业有一定挑战性。",
    "案例很贴近实际工作，受益匪浅。",
    "内容扎实，老师答疑也很及时。",
    "希望增加更多实战项目。",
]

QA_TEMPLATES = [
    ("课时 2 的练习题怎么做？", "卡在第三小题，能给点提示吗？"),
    ("作业截止时间能不能延后？", "本周课业较重，希望能延后两天。"),
    ("视频在 12 分 30 秒处的代码示例", "这个例子有什么实际应用场景？"),
]

NOTE_TEMPLATES = [
    "记一下这一节的重点：理解概念后再写代码。",
    "老师强调的边界条件容易错，下次刷题时注意。",
    "整理一下今天的知识点，串成自己的笔记。",
]


class Command(BaseCommand):
    help = "一键生成毕业设计答辩用演示数据（教师/学生/课程/作业/考试/提交/评价等）。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="先清空已有演示数据（仅清理 teacher1/2 与 student1..10 名下的相关记录）。",
        )
        parser.add_argument(
            "--password",
            default="demo1234",
            help="演示账号统一密码（默认 demo1234）。",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]
        if options["reset"]:
            self._reset_demo_data()

        self.stdout.write(self.style.MIGRATE_HEADING("[1/6] 创建演示用户..."))
        teachers = self._ensure_teachers(password)
        students = self._ensure_students(password)

        self.stdout.write(self.style.MIGRATE_HEADING("[2/6] 创建课程与课时..."))
        courses = self._ensure_courses(teachers)
        course_lessons = self._ensure_lessons(courses)

        self.stdout.write(self.style.MIGRATE_HEADING("[3/6] 创建作业、考试、公告与日历事件..."))
        course_assignments = self._ensure_assignments(courses)
        course_exams = self._ensure_exams(courses)
        self._ensure_announcements(courses)
        self._ensure_events(courses)

        self.stdout.write(self.style.MIGRATE_HEADING("[4/6] 学生选课与学习进度..."))
        self._enroll_students(students, courses)
        self._make_progress(students, courses, course_lessons)

        self.stdout.write(self.style.MIGRATE_HEADING("[5/6] 提交、评价、笔记、收藏、问答..."))
        self._submit_assignments(students, course_assignments)
        self._submit_exams(students, course_exams)
        self._review_courses(students, courses)
        self._favorite_courses(students, courses)
        self._make_notes(students, course_lessons)
        self._make_qa(students, teachers, courses)

        self.stdout.write(self.style.MIGRATE_HEADING("[6/6] 通知、私信、成就..."))
        self._make_notifications(students)
        self._make_messages(students, teachers)
        self._grant_achievements(students)

        self._print_summary(password, teachers, students, courses)

    # ---------------------------------------------------------------- helpers

    def _reset_demo_data(self):
        self.stdout.write(self.style.WARNING("--reset：正在清理旧演示数据..."))
        usernames = [t["username"] for t in TEACHERS] + [
            f"student{i + 1}" for i in range(len(STUDENT_FIRST_NAMES))
        ]
        qs = User.objects.filter(username__in=usernames)
        deleted_count = qs.count()
        # 级联删除会一并清掉这些用户名下的课程/选课/提交/通知等。
        qs.delete()
        self.stdout.write(self.style.WARNING(f"  已删除 {deleted_count} 个演示用户及其级联数据。"))

    def _ensure_teachers(self, password: str) -> list[User]:
        teachers: list[User] = []
        for data in TEACHERS:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "email": data["email"],
                },
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"role": UserProfile.Role.TEACHER, "bio": data["bio"]},
            )
            teachers.append(user)
        return teachers

    def _ensure_students(self, password: str) -> list[User]:
        students: list[User] = []
        for idx, name in enumerate(STUDENT_FIRST_NAMES, start=1):
            username = f"student{idx}"
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": name,
                    "last_name": "同学",
                    "email": f"{username}@demo.local",
                },
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"role": UserProfile.Role.STUDENT, "bio": f"我是{name}，正在努力学习。"},
            )
            students.append(user)
        return students

    def _ensure_courses(self, teachers: list[User]) -> list[Course]:
        courses: list[Course] = []
        for data in COURSES:
            teacher = teachers[data["teacher_idx"]]
            course, _ = Course.objects.get_or_create(
                title=data["title"],
                teacher=teacher,
                defaults={
                    "description": data["description"],
                    "category": data["category"],
                    "tags": data["tags"],
                    "level": data["level"],
                    "price": data["price"],
                    "is_published": data["is_published"],
                },
            )
            courses.append(course)
        return courses

    def _ensure_lessons(self, courses: list[Course]) -> dict[int, list[Lesson]]:
        result: dict[int, list[Lesson]] = {}
        for course in courses:
            titles = LESSON_TEMPLATES.get(course.title, [])
            lessons: list[Lesson] = []
            for order, title in enumerate(titles, start=1):
                lesson, _ = Lesson.objects.get_or_create(
                    course=course,
                    title=title,
                    defaults={
                        "description": f"{course.title} 的第 {order} 节：{title}。",
                        "order": order,
                    },
                )
                lessons.append(lesson)
            result[course.id] = lessons
        return result

    def _ensure_assignments(self, courses: list[Course]) -> dict[int, list[Assignment]]:
        result: dict[int, list[Assignment]] = {}
        now = timezone.now()
        for course in courses:
            tpl = ASSIGNMENT_TEMPLATES.get(course.title, [])
            assignments: list[Assignment] = []
            for idx, (title, desc) in enumerate(tpl):
                # 第一份作业截止已过，便于演示"已截止"状态；其余在未来。
                due = now - timedelta(days=2) if idx == 0 else now + timedelta(days=7 + idx)
                assignment, _ = Assignment.objects.get_or_create(
                    course=course,
                    title=title,
                    defaults={"description": desc, "due_date": due},
                )
                assignments.append(assignment)
            result[course.id] = assignments
        return result

    def _ensure_exams(self, courses: list[Course]) -> dict[int, Exam | None]:
        result: dict[int, Exam | None] = {}
        now = timezone.now()
        for course in courses:
            tpl = EXAM_TEMPLATES.get(course.title)
            if not tpl:
                result[course.id] = None
                continue
            title, desc = tpl
            exam, _ = Exam.objects.get_or_create(
                course=course,
                title=title,
                defaults={
                    "description": desc,
                    # 当前时间窗内：从 1 天前到 14 天后，便于演示"可提交"
                    "start_time": now - timedelta(days=1),
                    "end_time": now + timedelta(days=14),
                },
            )
            result[course.id] = exam
        return result

    def _ensure_announcements(self, courses: list[Course]) -> None:
        for course in courses:
            Announcement.objects.get_or_create(
                course=course,
                title=f"欢迎学习《{course.title}》",
                defaults={
                    "content": "请按时完成作业和考试，遇到问题可在课程问答区提问。",
                    "is_pinned": True,
                },
            )

    def _ensure_events(self, courses: list[Course]) -> None:
        now = timezone.now()
        for offset, course in enumerate(courses):
            CourseEvent.objects.get_or_create(
                course=course,
                title=f"{course.title} - 直播答疑",
                defaults={
                    "description": "本周直播答疑，欢迎参与。",
                    "event_type": CourseEvent.EventType.LIVE,
                    "start_time": now + timedelta(days=3 + offset),
                    "end_time": now + timedelta(days=3 + offset, hours=1),
                },
            )

    def _enroll_students(self, students: list[User], courses: list[Course]) -> None:
        published = [c for c in courses if c.is_published]
        for idx, student in enumerate(students):
            ranked = sorted(
                published,
                key=lambda c: self._stable_rand("enroll", student.id, c.id),
            )
            # 默认每位学生选 3 门，前两位多选 1 门以制造差异
            take = 4 if idx < 2 and len(ranked) >= 4 else min(3, len(ranked))
            for course in ranked[:take]:
                Enrollment.objects.get_or_create(student=student, course=course)

    def _make_progress(
        self,
        students: list[User],
        courses: list[Course],
        course_lessons: dict[int, list[Lesson]],
    ) -> None:
        """为已选课的学生制造学习进度。前 3 个学生在第一门课完成全部课时（触发证书）。"""
        # 让第一门已上架的课用于"完成全部课时 -> 证书"演示
        published = [c for c in courses if c.is_published]
        if not published:
            return
        flagship = published[0]
        flagship_lessons = course_lessons.get(flagship.id, [])

        for idx, student in enumerate(students):
            for enrollment in Enrollment.objects.filter(student=student):
                lessons = course_lessons.get(enrollment.course_id, [])
                if not lessons:
                    continue
                if enrollment.course_id == flagship.id and idx < 3:
                    target_lessons = lessons  # 完成全部
                else:
                    # 完成前若干节（按学生序号制造差异，至少 1 节）
                    take = max(1, min(len(lessons), idx % len(lessons) + 1))
                    target_lessons = lessons[:take]
                for lesson in target_lessons:
                    LessonProgress.objects.get_or_create(student=student, lesson=lesson)

        # 对完成全部课时的学生，颁发证书（与生产代码同样的算法）
        for student in students:
            for course in published:
                self._maybe_issue_certificate(student, course)

    def _maybe_issue_certificate(self, student: User, course: Course) -> None:
        total = course.lessons.count()
        if total == 0:
            return
        completed = LessonProgress.objects.filter(student=student, lesson__course=course).count()
        if completed < total:
            return
        if Certificate.objects.filter(student=student, course=course).exists():
            return
        raw = f"{student.id}-{course.id}-demo"
        cert_id = hashlib.sha256(raw.encode()).hexdigest()[:16].upper()
        Certificate.objects.create(
            student=student, course=course, certificate_id=f"CERT-{cert_id}"
        )

    @staticmethod
    def _stable_rand(*parts: object) -> float:
        """基于输入键的确定性 [0,1) 浮点值，使重复运行幂等。"""
        key = "|".join(str(p) for p in parts)
        digest = hashlib.md5(key.encode()).hexdigest()
        return int(digest[:8], 16) / 0xFFFFFFFF

    @staticmethod
    def _stable_pick(seq: list, *parts: object):
        digest = hashlib.md5("|".join(str(p) for p in parts).encode()).hexdigest()
        return seq[int(digest[:8], 16) % len(seq)]

    def _submit_assignments(
        self,
        students: list[User],
        course_assignments: dict[int, list[Assignment]],
    ) -> None:
        for student in students:
            enrolled_course_ids = list(
                Enrollment.objects.filter(student=student).values_list("course_id", flat=True)
            )
            for course_id in enrolled_course_ids:
                for assignment in course_assignments.get(course_id, []):
                    if self._stable_rand("submit", student.id, assignment.id) > 0.7:
                        continue
                    submission, created = AssignmentSubmission.objects.get_or_create(
                        assignment=assignment,
                        student=student,
                        defaults={
                            "answer_text": "这是我的作业答案，包含完整的思路与代码。",
                        },
                    )
                    if not created:
                        continue
                    if self._stable_rand("grade", student.id, assignment.id) < 0.6:
                        submission.grade = Decimal(
                            str(self._stable_pick([72, 80, 85, 88, 92, 96], "g", student.id, assignment.id))
                        )
                        submission.feedback = self._stable_pick(
                            ["完成度不错，继续保持。", "思路清晰，注意代码风格。", "需要补充边界条件分析。"],
                            "fb", student.id, assignment.id,
                        )
                        submission.save(update_fields=["grade", "feedback"])

    def _submit_exams(
        self,
        students: list[User],
        course_exams: dict[int, Exam | None],
    ) -> None:
        for student in students:
            enrolled_course_ids = list(
                Enrollment.objects.filter(student=student).values_list("course_id", flat=True)
            )
            for course_id in enrolled_course_ids:
                exam = course_exams.get(course_id)
                if exam is None:
                    continue
                if self._stable_rand("exam-submit", student.id, exam.id) > 0.6:
                    continue
                submission, created = ExamSubmission.objects.get_or_create(
                    exam=exam,
                    student=student,
                    defaults={"answer_text": "这是我的考试答卷。"},
                )
                if not created:
                    continue
                if self._stable_rand("exam-grade", student.id, exam.id) < 0.5:
                    submission.score = Decimal(
                        str(self._stable_pick([65, 75, 80, 85, 90, 95], "es", student.id, exam.id))
                    )
                    submission.feedback = "整体作答较好，继续努力。"
                    submission.save(update_fields=["score", "feedback"])

    def _review_courses(self, students: list[User], courses: list[Course]) -> None:
        for student in students:
            enrolled_courses = Course.objects.filter(enrollments__student=student)
            for course in enrolled_courses:
                if self._stable_rand("review", student.id, course.id) > 0.5:
                    continue
                CourseReview.objects.get_or_create(
                    course=course,
                    student=student,
                    defaults={
                        "rating": self._stable_pick([3, 4, 4, 5, 5, 5], "rating", student.id, course.id),
                        "comment": self._stable_pick(REVIEW_COMMENTS, "rc", student.id, course.id),
                    },
                )

    def _favorite_courses(self, students: list[User], courses: list[Course]) -> None:
        published = [c for c in courses if c.is_published]
        for student in students:
            # 每个学生确定性地收藏 2 门（按哈希排序后取前两个）
            ranked = sorted(
                published,
                key=lambda c: self._stable_rand("fav", student.id, c.id),
            )
            for course in ranked[:2]:
                CourseFavorite.objects.get_or_create(student=student, course=course)

    def _make_notes(
        self,
        students: list[User],
        course_lessons: dict[int, list[Lesson]],
    ) -> None:
        for student in students:
            enrolled_course_ids = list(
                Enrollment.objects.filter(student=student).values_list("course_id", flat=True)
            )
            for course_id in enrolled_course_ids:
                lessons = course_lessons.get(course_id, [])
                if not lessons:
                    continue
                lesson = self._stable_pick(lessons, "note-lesson", student.id, course_id)
                LessonNote.objects.get_or_create(
                    student=student,
                    lesson=lesson,
                    defaults={
                        "content": self._stable_pick(NOTE_TEMPLATES, "note", student.id, lesson.id),
                        "is_public": self._stable_rand("note-public", student.id, lesson.id) < 0.3,
                    },
                )

    def _make_qa(
        self,
        students: list[User],
        teachers: list[User],
        courses: list[Course],
    ) -> None:
        published = [c for c in courses if c.is_published]
        for course in published:
            for i in range(min(2, len(students))):
                title, content = QA_TEMPLATES[i % len(QA_TEMPLATES)]
                question, created = CourseQA.objects.get_or_create(
                    course=course,
                    author=students[i],
                    title=title,
                    defaults={"content": content},
                )
                if not created:
                    continue
                accepted = self._stable_rand("qa-accept", course.id, i) < 0.5
                QAAnswer.objects.create(
                    question=question,
                    author=course.teacher,
                    content="可以参考课时讲解的思路，先理清逻辑再写代码。如果还卡，欢迎再提问。",
                    is_accepted=accepted,
                )
                if accepted:
                    question.is_resolved = True
                    question.save(update_fields=["is_resolved"])

    def _make_notifications(self, students: list[User]) -> None:
        for student in students[:5]:
            Notification.objects.get_or_create(
                user=student,
                title="欢迎使用在线学习平台",
                defaults={
                    "message": "你可以在课程中心选课、查看作业与考试，并在通知中心查看最新动态。",
                    "link": "/courses/",
                },
            )

    def _make_messages(self, students: list[User], teachers: list[User]) -> None:
        if not teachers or not students:
            return
        teacher = teachers[0]
        for student in students[:3]:
            Message.objects.get_or_create(
                sender=teacher,
                receiver=student,
                subject="同学你好",
                defaults={"content": "看到你最近的学习进度不错，继续加油！"},
            )

    def _grant_achievements(self, students: list[User]) -> None:
        # 仅在已通过 seed_achievements 注入定义后才生效
        first_lesson = Achievement.objects.filter(code="first_lesson").first()
        if first_lesson:
            for student in students:
                if LessonProgress.objects.filter(student=student).exists():
                    UserAchievement.objects.get_or_create(user=student, achievement=first_lesson)
        first_cert = Achievement.objects.filter(code="first_cert").first()
        if first_cert:
            for student in students:
                if Certificate.objects.filter(student=student).exists():
                    UserAchievement.objects.get_or_create(user=student, achievement=first_cert)

    # ----------------------------------------------------------------- output

    def _print_summary(
        self,
        password: str,
        teachers: list[User],
        students: list[User],
        courses: list[Course],
    ) -> None:
        success = self.style.SUCCESS
        self.stdout.write("")
        self.stdout.write(success("=" * 60))
        self.stdout.write(success("演示数据生成完成"))
        self.stdout.write(success("=" * 60))
        self.stdout.write(f"教师账号 ({len(teachers)})：")
        for t in teachers:
            self.stdout.write(f"  - {t.username} / {password}")
        self.stdout.write(f"学生账号 ({len(students)})：")
        for s in students:
            self.stdout.write(f"  - {s.username} / {password}")
        self.stdout.write(f"课程 ({len(courses)})：")
        for c in courses:
            flag = "上架" if c.is_published else "下架"
            self.stdout.write(f"  - 《{c.title}》[{flag}] - 教师 {c.teacher.username}")
        self.stdout.write("")
        self.stdout.write("统计：")
        self.stdout.write(f"  Enrollments={Enrollment.objects.count()}  "
                          f"LessonProgress={LessonProgress.objects.count()}  "
                          f"Certificates={Certificate.objects.count()}")
        self.stdout.write(f"  AssignmentSubmissions={AssignmentSubmission.objects.count()}  "
                          f"ExamSubmissions={ExamSubmission.objects.count()}  "
                          f"Reviews={CourseReview.objects.count()}")
        self.stdout.write("")
        self.stdout.write(success("现在可以登录平台进行答辩演示了，祝顺利！"))
