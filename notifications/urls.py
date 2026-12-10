
from django.urls import path

from .views import (
    NotificationListView,
    MarkNotificationReadView,
    MarkAllNotificationsReadView,
    UnreadNotificationCountView
)

urlpatterns = [

    # List all notifications
    path(
        "",
        NotificationListView.as_view(),
        name="notification-list"
    ),

    # Mark one notification as read
    path(
        "<int:pk>/read/",
        MarkNotificationReadView.as_view(),
        name="notification-read"
    ),

    # Mark all notifications as read
    path(
        "read-all/",
        MarkAllNotificationsReadView.as_view(),
        name="notification-read-all"
    ),

    # Get unread notification count
    path(
        "unread-count/",
        UnreadNotificationCountView.as_view(),
        name="notification-unread-count"
    ),

]
