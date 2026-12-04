
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from accounts.permissions import HasPermission

from .models import Notification
from .serializers import NotificationSerializer


# List notifications of logged-in user
class NotificationListView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("notifications.view")
    ]

    def get(self, request):

        notifications = Notification.objects.filter(
            user=request.user
        ).order_by("-created_at")

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# Mark one notification as read
class MarkNotificationReadView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("notifications.view")
    ]

    def patch(self, request, pk):

        notification = Notification.objects.filter(
            id=pk,
            user=request.user
        ).first()

        if not notification:
            return Response(
                {"error": "Notification not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        notification.is_read = True
        notification.save(update_fields=["is_read"])

        return Response(
            {"message": "Notification marked as read."},
            status=status.HTTP_200_OK
        )


# Mark all notifications as read
class MarkAllNotificationsReadView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("notifications.view")
    ]

    def post(self, request):

        updated_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True)

        return Response(
            {
                "message": "All notifications marked as read.",
                "updated_count": updated_count
            },
            status=status.HTTP_200_OK
        )


# Get unread notification count
class UnreadNotificationCountView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("notifications.view")
    ]

    def get(self, request):

        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

        return Response(
            {"unread_count": unread_count},
            status=status.HTTP_200_OK
        )
