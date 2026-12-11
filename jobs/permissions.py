
from rest_framework.permissions import BasePermission, SAFE_METHODS, IsAuthenticated

from companies.models import CompanyMember
from jobs.models import Job


def get_user_role(user):
    role = getattr(user, "role", None)

    if role is None:
        return ""

    return str(getattr(role, "name", role)).strip().lower()


def get_company_membership(user):
    if not user or not user.is_authenticated or not user.is_active:
        return None

    try:
        return user.company_membership
    except (CompanyMember.DoesNotExist, AttributeError):
        return None


def can_manage_company_jobs(user, company):
    """
    Company Admins and Recruiters can manage jobs
    belonging to their own company.
    """

    membership = get_company_membership(user)

    if not membership or not company:
        return False

    return (
        membership.company_id == company.id
        and membership.role_in_company in [
            CompanyMember.Role.ADMIN,
            CompanyMember.Role.RECRUITER,
        ]
    )


class IsRecruiterOrReadOnly(BasePermission):
    """
    Anyone can read public jobs.

    Only company Admins and Recruiters can create jobs
    for their own company.
    """

    def has_permission(self, request, view):

        if request.method in SAFE_METHODS:
            return True

        if not request.user or not request.user.is_authenticated:
            return False

        company_id = request.data.get("company")

        # Detail updates and deletes commonly omit the company field. In that
        # case, authorize against the job's existing company.
        if not company_id:
            job_id = getattr(view, "kwargs", {}).get("pk")
            if not job_id:
                return False
            try:
                company_id = Job.objects.only("company_id").get(pk=job_id).company_id
            except Job.DoesNotExist:
                return False

        return CompanyMember.objects.filter(
            user=request.user,
            company_id=company_id,
            role_in_company__in=[
                CompanyMember.Role.ADMIN,
                CompanyMember.Role.RECRUITER,
            ],
        ).exists()

    def has_object_permission(self, request, view, obj):

        if request.method in SAFE_METHODS:
            if (
                obj.status == "PUBLISHED"
                and obj.company.status == "VERIFIED"
            ):
                return True

            return can_manage_company_jobs(
                request.user,
                obj.company
            )

        return can_manage_company_jobs(
            request.user,
            obj.company
        )


class IsPlatformAdmin(IsAuthenticated):

    def has_permission(self, request, view):

        return (
            super().has_permission(request, view)
            and (
                request.user.is_staff
                or request.user.is_superuser
                or get_user_role(request.user) == "admin"
            )
        )
