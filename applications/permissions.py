
from rest_framework.permissions import BasePermission


def get_user_role(user):
    role = getattr(user, "role", None)

    if role is None:
        return ""

    return str(getattr(role, "name", role)).strip().lower()


class IsCandidateOrRecruiter(BasePermission):

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and get_user_role(user) in {
                "candidate",
                "recruiter",
                "company_admin",
            }
        )

    def has_object_permission(self, request, view, obj):
        role = get_user_role(request.user)

        # Candidate can access only their own application
        if role == "candidate":
            return getattr(obj, "candidate_id", None) == request.user.id

        # Recruiter can access applications for jobs they posted
        if role == "recruiter":
            job = getattr(obj, "job", obj)
            return getattr(job, "posted_by_id", None) == request.user.id

        # Company-admin ownership will be added after checking
        # the actual Company and Job model relationships
        return False


class IsCandidate(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and get_user_role(request.user) == "candidate"
        )


class IsRecruiter(BasePermission):

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and get_user_role(request.user) in {
                "recruiter",
                "company_admin",
            }
        )

    def has_object_permission(self, request, view, obj):
        role = get_user_role(request.user)

        job = getattr(obj, "job", obj)

        # Recruiter can access only their own posted jobs
        if role == "recruiter":
            return getattr(job, "posted_by_id", None) == request.user.id

        # Company-admin ownership needs the actual Company relationship
        return False
