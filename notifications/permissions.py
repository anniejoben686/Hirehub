
from rest_framework.permissions import BasePermission


def get_user_role(user):
    role = getattr(user, "role", None)

    if role is None:
        return ""

    return str(getattr(role, "name", role)).strip().lower()


class IsNotificationOwner(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id
