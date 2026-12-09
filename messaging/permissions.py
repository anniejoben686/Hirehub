
from rest_framework.permissions import BasePermission
from companies.models import CompanyMember


class IsConversationParticipant(BasePermission):

    def has_object_permission(self, request, view, obj):

        user = request.user

        # Support both Conversation and Message objects
        conversation = getattr(obj, "conversation", obj)

        application = conversation.application

        # Candidate can access their own conversation
        if application.candidate_id == user.id:
            return True

        # Recruiters of the same company can access
        return CompanyMember.objects.filter(
            company=application.job.company,
            user=user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()
