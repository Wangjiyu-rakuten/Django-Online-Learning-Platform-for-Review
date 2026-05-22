from __future__ import annotations

from django.http import HttpRequest

from .models import Notification


def notifications_context(request: HttpRequest) -> dict:
    """
    全局上下文：未读通知数量、最近通知、未读私信数量。
    """

    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}

    qs = Notification.objects.filter(user=user).order_by("-created_at")
    unread_count = qs.filter(is_read=False).count()
    recent_notifications = list(qs[:3])

    from courses.models import Message
    unread_messages = Message.objects.filter(receiver=user, is_read=False).count()

    return {
        "global_unread_notifications": unread_count,
        "global_recent_notifications": recent_notifications,
        "global_unread_messages": unread_messages,
    }


