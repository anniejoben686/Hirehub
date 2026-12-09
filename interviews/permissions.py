
from rest_framework.permissions import BasePermission

from companies.models import CompanyMember


class IsCandidate(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user.role, "name", "").strip().lower() == "candidate"
        )


class IsCompanyRecruiter(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        return CompanyMember.objects.filter(
            user=user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()


class IsCompanyInterviewer(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not user or not user.is_authenticated:
            return False

        return CompanyMember.objects.filter(
            user=user,
            role_in_company="INTERVIEWER"
        ).exists()


class IsAssignedInterviewer(BasePermission):

    def has_permission(self, request, view):

        return (
            request.user
            and request.user.is_authenticated
        )

    def has_object_permission(self, request, view, obj):

        return obj.interviewer_id == request.user.id
