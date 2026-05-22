from django import forms

from .models import (
    Announcement,
    Assignment,
    AssignmentSubmission,
    CheckIn,
    Course,
    CourseEvent,
    CourseOutline,
    CourseQA,
    CourseResource,
    CourseReview,
    Discussion,
    Exam,
    ExamSubmission,
    GroupTask,
    GroupTaskSubmission,
    Lesson,
    LessonNote,
    Message,
    Poll,
    PollOption,
    QAAnswer,
    Quiz,
    QuizQuestion,
    StudyGroup,
    StudyPlan,
)


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["title", "description", "cover", "category", "tags", "level", "price", "is_published"]
        labels = {
            "title": "课程标题",
            "description": "课程介绍",
            "cover": "封面图片",
            "category": "课程分类",
            "tags": "课程标签（逗号分隔）",
            "level": "课程难度",
            "price": "价格（元）",
            "is_published": "是否上架（学生是否可见）",
        }


class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ["title", "description", "video", "attachment", "order"]
        labels = {
            "title": "课时标题",
            "description": "说明",
            "video": "视频文件",
            "attachment": "课件 / 附件",
            "order": "排序",
        }


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ["title", "description", "attachment", "due_date"]
        labels = {
            "title": "作业标题",
            "description": "作业说明",
            "attachment": "作业附件",
            "due_date": "截止时间",
        }
        widgets = {
            "due_date": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class AssignmentSubmissionForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ["file", "answer_text"]
        labels = {
            "file": "作业文件",
            "answer_text": "文字答案",
        }


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ["title", "description", "paper", "start_time", "end_time"]
        labels = {
            "title": "考试标题",
            "description": "考试说明",
            "paper": "试卷文件",
            "start_time": "开始时间",
            "end_time": "结束时间",
        }
        widgets = {
            "start_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class ExamSubmissionForm(forms.ModelForm):
    class Meta:
        model = ExamSubmission
        fields = ["file", "answer_text"]
        labels = {
            "file": "答卷文件",
            "answer_text": "文字答案",
        }


class AssignmentGradeForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ["grade", "feedback"]
        labels = {
            "grade": "成绩",
            "feedback": "评语",
        }


class ExamGradeForm(forms.ModelForm):
    class Meta:
        model = ExamSubmission
        fields = ["score", "feedback"]
        labels = {
            "score": "分数",
            "feedback": "评语",
        }


class DiscussionForm(forms.ModelForm):
    class Meta:
        model = Discussion
        fields = ["content"]
        labels = {
            "content": "发表内容",
        }
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "发表你的看法或问题……",
                }
            )
        }


class CourseReviewForm(forms.ModelForm):
    class Meta:
        model = CourseReview
        fields = ["rating", "comment"]
        labels = {
            "rating": "评分（1-5 星）",
            "comment": "评价",
        }
        widgets = {
            "rating": forms.RadioSelect(),
            "comment": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "可以写一写你对课程内容、讲解方式等的看法（可选）",
                }
            ),
        }


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "content", "is_pinned"]
        labels = {
            "title": "公告标题",
            "content": "公告内容",
            "is_pinned": "置顶",
        }
        widgets = {
            "content": forms.Textarea(attrs={"rows": 5, "placeholder": "请输入公告内容..."}),
        }


class LessonNoteForm(forms.ModelForm):
    class Meta:
        model = LessonNote
        fields = ["content", "is_public"]
        labels = {
            "content": "笔记内容",
            "is_public": "公开笔记（其他同学可见）",
        }
        widgets = {
            "content": forms.Textarea(attrs={"rows": 6, "placeholder": "在这里记录你的学习笔记..."}),
        }


class StudyPlanForm(forms.ModelForm):
    class Meta:
        model = StudyPlan
        fields = ["title", "description", "weekly_hours", "weekly_lessons", "start_date", "end_date"]
        labels = {
            "title": "计划名称",
            "description": "计划描述",
            "weekly_hours": "每周学习时长目标（小时）",
            "weekly_lessons": "每周课时完成目标",
            "start_date": "开始日期",
            "end_date": "结束日期",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "描述你的学习目标..."}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class CourseQAForm(forms.ModelForm):
    class Meta:
        model = CourseQA
        fields = ["title", "content"]
        labels = {
            "title": "问题标题",
            "content": "问题描述",
        }
        widgets = {
            "content": forms.Textarea(attrs={"rows": 4, "placeholder": "详细描述你的问题..."}),
        }


class QAAnswerForm(forms.ModelForm):
    class Meta:
        model = QAAnswer
        fields = ["content"]
        labels = {
            "content": "回答内容",
        }
        widgets = {
            "content": forms.Textarea(attrs={"rows": 4, "placeholder": "输入你的回答..."}),
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["subject", "content"]
        labels = {
            "subject": "主题",
            "content": "内容",
        }
        widgets = {
            "content": forms.Textarea(attrs={"rows": 5, "placeholder": "输入消息内容..."}),
        }


class CourseEventForm(forms.ModelForm):
    class Meta:
        model = CourseEvent
        fields = ["title", "description", "event_type", "start_time", "end_time"]
        labels = {
            "title": "事件标题",
            "description": "说明",
            "event_type": "事件类型",
            "start_time": "开始时间",
            "end_time": "结束时间",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "start_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_time": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


class CheckInForm(forms.ModelForm):
    class Meta:
        model = CheckIn
        fields = ["title", "checkin_type", "code", "expire_minutes"]
        labels = {"title": "签到标题", "checkin_type": "签到方式", "code": "签到口令", "expire_minutes": "有效时长（分钟）"}


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ["title", "description", "lesson", "time_limit", "pass_score", "is_published"]
        labels = {"title": "测验标题", "description": "说明", "lesson": "关联课时（可选）", "time_limit": "时限（分钟，0为不限时）", "pass_score": "及格分（百分制）", "is_published": "立即发布"}


class QuizQuestionForm(forms.ModelForm):
    class Meta:
        model = QuizQuestion
        fields = ["question_type", "content", "option_a", "option_b", "option_c", "option_d", "correct_answer", "points", "order"]
        labels = {
            "question_type": "题型", "content": "题目内容",
            "option_a": "选项A", "option_b": "选项B", "option_c": "选项C（单选/多选时填写）", "option_d": "选项D（单选/多选时填写）",
            "correct_answer": "正确答案", "points": "分值", "order": "排序",
        }
        widgets = {"content": forms.Textarea(attrs={"rows": 3})}


class CourseResourceForm(forms.ModelForm):
    class Meta:
        model = CourseResource
        fields = ["title", "description", "resource_type", "file", "link"]
        labels = {"title": "资源名称", "description": "资源描述", "resource_type": "资源类型", "file": "上传文件", "link": "外部链接"}
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}


class PollForm(forms.ModelForm):
    class Meta:
        model = Poll
        fields = ["title", "description", "poll_type", "is_anonymous", "allow_multiple"]
        labels = {"title": "标题", "description": "说明", "poll_type": "类型", "is_anonymous": "匿名投票", "allow_multiple": "允许多选"}
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}


class PollOptionForm(forms.ModelForm):
    class Meta:
        model = PollOption
        fields = ["text", "order"]
        labels = {"text": "选项内容", "order": "排序"}


class StudyGroupForm(forms.ModelForm):
    class Meta:
        model = StudyGroup
        fields = ["name"]
        labels = {"name": "小组名称"}


class GroupTaskForm(forms.ModelForm):
    class Meta:
        model = GroupTask
        fields = ["title", "description", "due_date", "attachment"]
        labels = {"title": "任务标题", "description": "任务说明", "due_date": "截止时间", "attachment": "附件"}
        widgets = {"description": forms.Textarea(attrs={"rows": 3}), "due_date": forms.DateTimeInput(attrs={"type": "datetime-local"})}


class GroupTaskSubmissionForm(forms.ModelForm):
    class Meta:
        model = GroupTaskSubmission
        fields = ["content", "file"]
        labels = {"content": "提交内容", "file": "提交文件"}
        widgets = {"content": forms.Textarea(attrs={"rows": 4, "placeholder": "描述你的小组成果..."})}


class GroupTaskGradeForm(forms.ModelForm):
    class Meta:
        model = GroupTaskSubmission
        fields = ["score", "feedback"]
        labels = {"score": "评分", "feedback": "反馈"}


class CourseOutlineForm(forms.ModelForm):
    class Meta:
        model = CourseOutline
        fields = ["title", "description", "parent", "lesson", "order"]
        labels = {"title": "节点标题", "description": "说明", "parent": "上级节点", "lesson": "关联课时", "order": "排序"}
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

