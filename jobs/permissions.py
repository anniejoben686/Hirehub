from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.permissions import IsAuthenticated


def get_user_role(user):
    role = getattr(user, "role", None)

    if role is None:
        return ""

    return str(getattr(role, "name", role)).strip().lower()


class IsRecruiterOrReadOnly(BasePermission):
    """
    Public users can view published jobs.

    Recruiters and company admins can create jobs.
    A job can only be modified by its original poster.
    """

    allowed_roles = {
        "recruiter",
        "company_admin",
    }

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        user = request.user

        return (
            user
            and user.is_authenticated
            and get_user_role(user) in self.allowed_roles
        )

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            if obj.status == "PUBLISHED":
                return True

            return (
                request.user.is_authenticated
                and obj.posted_by_id == request.user.id
            )

        return (
            request.user.is_authenticated
            and get_user_role(request.user) in self.allowed_roles
            and obj.posted_by_id == request.user.id
        )


class IsPlatformAdmin(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and (
            request.user.is_staff
            or request.user.is_superuser
            or get_user_role(request.user) == "admin"
        )
