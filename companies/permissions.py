from rest_framework.permissions import BasePermission
from .models import CompanyMember


class IsCompanyMember(BasePermission):

    message = "You must belong to a company to access this resource."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        try:
            user.company_membership
            return True
        except CompanyMember.DoesNotExist:
            return False


class IsCompanyAdmin(BasePermission):

    message = "Only company admins can perform this action."

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        try:
            membership = user.company_membership
            return membership.role_in_company == CompanyMember.Role.ADMIN
        except CompanyMember.DoesNotExist:
            return False
