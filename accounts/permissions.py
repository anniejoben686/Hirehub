from rest_framework.permissions import BasePermission


def HasPermission(codename):

    class RequiredPermission(BasePermission):

        message = "You do not have permission to perform this action."

        def has_permission(self, request, view):

            user = request.user

            # Check authentication
            if not user or not user.is_authenticated:
                return False

            # Check whether the account is active
            if not user.is_active:
                return False

            # Check whether the user has an assigned role
            if not user.role_id:
                return False

            # Check whether the assigned role has the required permission
            return user.role.permissions.filter(
                codename=codename
            ).exists()

    return RequiredPermission


def HasRolePermission(role_name, codename):
    """Require an explicit application role and one of its permissions."""

    class RequiredRolePermission(BasePermission):

        message = "You do not have permission to perform this action."

        def has_permission(self, request, view):

            user = request.user

            if (
                not user
                or not user.is_authenticated
                or not user.is_active
                or not user.role_id
            ):
                return False

            return (
                user.role.name == role_name
                and user.role.permissions.filter(codename=codename).exists()
            )

    return RequiredRolePermission
