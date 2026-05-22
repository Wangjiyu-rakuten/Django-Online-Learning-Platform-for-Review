"""
Celery async tasks for expensive/background operations.
Keeps view response times fast by offloading notifications,
certificate generation, and analytics to the task queue.
"""
import hashlib
import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="courses.send_notification")
def send_notification_task(user_id, title, message, link=""):
    """Create a Notification record asynchronously."""
    from accounts.models import Notification
    logger.debug(
        "async_notification_start user_id=%s title=%s has_link=%s",
        user_id, title, bool(link),
    )
    try:
        Notification.objects.create(
            user_id=user_id, title=title, message=message, link=link,
        )
    except Exception:
        # 不抛出异常以免阻塞 Celery 重试，但记录完整堆栈
        logger.exception(
            "async_notification_failed user_id=%s title=%s",
            user_id, title,
        )
        return
    logger.info("async_notification user_id=%s title=%s", user_id, title)


@shared_task(name="courses.try_issue_certificate")
def try_issue_certificate_task(student_id, course_id):
    """Check if student completed all lessons and issue certificate if so."""
    from courses.models import Course, LessonProgress, Certificate

    course = Course.objects.filter(id=course_id).first()
    if not course:
        logger.warning(
            "certificate_skip_course_missing student=%s course=%s",
            student_id, course_id,
        )
        return
    total = course.lessons.count()
    if total == 0:
        logger.debug(
            "certificate_skip_no_lessons student=%s course=%s",
            student_id, course_id,
        )
        return
    completed = LessonProgress.objects.filter(
        student_id=student_id, lesson__course=course,
    ).count()
    logger.debug(
        "certificate_progress student=%s course=%s completed=%s total=%s",
        student_id, course_id, completed, total,
    )
    if completed >= total and not Certificate.objects.filter(
        student_id=student_id, course=course,
    ).exists():
        raw = f"{student_id}-{course_id}-{timezone.now().isoformat()}"
        cert_id = hashlib.sha256(raw.encode()).hexdigest()[:16].upper()
        try:
            Certificate.objects.create(
                student_id=student_id, course=course, certificate_id=cert_id,
            )
        except Exception:
            logger.exception(
                "certificate_create_failed student=%s course=%s cert=%s",
                student_id, course_id, cert_id,
            )
            return
        send_notification_task.delay(
            student_id,
            f"Certificate earned: {course.title}",
            f"Congratulations! Certificate ID: {cert_id}",
        )
        logger.info("certificate_issued student=%s course=%s cert=%s", student_id, course_id, cert_id)


@shared_task(name="courses.check_achievements")
def check_achievements_task(user_id):
    """Evaluate and grant achievements asynchronously."""
    from courses.models import (
        Achievement, UserAchievement, LessonProgress,
        Certificate, Discussion, CourseQA,
    )

    completed_lessons = LessonProgress.objects.filter(student_id=user_id).count()
    certs = Certificate.objects.filter(student_id=user_id).count()
    posts = Discussion.objects.filter(author_id=user_id).count()
    questions = CourseQA.objects.filter(author_id=user_id).count()
    logger.debug(
        "achievement_eval user_id=%s lessons=%s certs=%s posts=%s questions=%s",
        user_id, completed_lessons, certs, posts, questions,
    )

    mapping = {
        "first_lesson": completed_lessons, "lesson_10": completed_lessons,
        "lesson_50": completed_lessons, "lesson_100": completed_lessons,
        "first_cert": certs, "cert_3": certs, "cert_5": certs,
        "first_post": posts, "post_10": posts,
        "first_question": questions,
    }

    granted = 0
    for achievement in Achievement.objects.all():
        if achievement.code in mapping:
            value = mapping[achievement.code]
            if value >= achievement.threshold:
                _, created = UserAchievement.objects.get_or_create(
                    user_id=user_id, achievement=achievement,
                )
                if created:
                    granted += 1
                    logger.info(
                        "achievement_granted user_id=%s code=%s threshold=%s actual=%s",
                        user_id, achievement.code, achievement.threshold, value,
                    )
    if granted == 0:
        logger.debug("achievement_no_new user_id=%s", user_id)


@shared_task(name="courses.send_bulk_announcement_notifications")
def send_bulk_announcement_notifications(course_id, announcement_title):
    """Notify all enrolled students about a new course announcement."""
    from courses.models import Enrollment
    enrolls = list(
        Enrollment.objects.filter(course_id=course_id).select_related("student")
    )
    if not enrolls:
        logger.warning(
            "bulk_announcement_no_subscribers course_id=%s title=%s",
            course_id, announcement_title,
        )
        return
    logger.debug(
        "bulk_announcement_dispatch course_id=%s title=%s targets=%s",
        course_id, announcement_title, len(enrolls),
    )
    for enroll in enrolls:
        send_notification_task.delay(
            enroll.student_id,
            f"New announcement: {announcement_title}",
            f"Check the course for details.",
        )
    logger.info(
        "bulk_announcement_dispatched course_id=%s title=%s targets=%s",
        course_id, announcement_title, len(enrolls),
    )
