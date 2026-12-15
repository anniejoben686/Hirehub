from rest_framework.permissions import BasePermission
from .models import CompanyMember


class IsCompanyMember(BasePermission):

    message = "You must belong to a company to access this resource."
    verification_message = (
        "Your company is awaiting platform verification. "
        "Company features are available after an administrator verifies it."
    )

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        if not user.is_active:
            return False

        try:
            membership = user.company_membership
        except CompanyMember.DoesNotExist:
            return False

        if membership.company.status != membership.company.Status.VERIFIED:
            self.message = self.verification_message
            return False

        return True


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
        except CompanyMember.DoesNotExist:
            return False

        if membership.company.status != membership.company.Status.VERIFIED:
            self.message = IsCompanyMember.verification_message
            return False

        if membership.role_in_company != CompanyMember.Role.ADMIN:
            return False

        return True
