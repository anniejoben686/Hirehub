
from rest_framework.permissions import BasePermission


class IsModerator(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user.role, "name", "").strip().lower() == "moderator"
        )
