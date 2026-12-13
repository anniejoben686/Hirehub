
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from applications.models import Application, ApplicationStatusHistory
from companies.models import CompanyMember

from .models import Interview, InterviewFeedback, Offer
from .serializers import (
    InterviewSerializer,
    InterviewFeedbackSerializer,
    OfferSerializer
)
from .permissions import (
    IsCompanyRecruiter,
    IsCompanyInterviewer,
    IsCandidate
)
from .pagination import InterviewPagination


# Schedule an interview for an application
class ScheduleInterviewView(APIView):

    permission_classes = [IsCompanyRecruiter]

    def post(self, request, pk):

        application = get_object_or_404(
            Application.objects.select_related("job__company"),
            id=pk
        )

        company = application.job.company

        # Check whether recruiter belongs to this company
        recruiter = CompanyMember.objects.filter(
            company=company,
            user=request.user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()

        if not recruiter:
            return Response(
                {"error": "You cannot schedule interviews for this application."},
                status=status.HTTP_403_FORBIDDEN
            )

        interviewer_id = request.data.get("interviewer")

        if not interviewer_id:
            return Response(
                {"error": "Interviewer is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check whether interviewer belongs to the same company
        interviewer = CompanyMember.objects.filter(
            company=company,
            user_id=interviewer_id,
            role_in_company="INTERVIEWER"
        ).exists()

        if not interviewer:
            return Response(
                {"error": "Interviewer must belong to the same company."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = InterviewSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        scheduled_at = serializer.validated_data["scheduled_at"]
        duration = serializer.validated_data["duration_minutes"]

        new_end = scheduled_at + timedelta(minutes=duration)

        # Check overlapping interviews
        existing_interviews = Interview.objects.filter(
            interviewer_id=interviewer_id,
            status="Scheduled"
        )

        for existing in existing_interviews:

            existing_end = (
                existing.scheduled_at
                + timedelta(minutes=existing.duration_minutes)
            )

            if scheduled_at < existing_end and new_end > existing.scheduled_at:
                return Response(
                    {"error": "Interviewer already has an overlapping interview."},
                    status=status.HTTP_409_CONFLICT
                )

        interview = serializer.save(
            application=application,
            interviewer_id=interviewer_id
        )

        return Response(
            InterviewSerializer(interview).data,
            status=status.HTTP_201_CREATED
        )


# List interviews
class InterviewListView(APIView):

    permission_classes = [IsCompanyRecruiter]

    def get(self, request):

        company_ids = CompanyMember.objects.filter(
            user=request.user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).values_list("company_id", flat=True)

        interviews = Interview.objects.filter(
            application__job__company_id__in=company_ids
        ).order_by("scheduled_at")

        paginator = InterviewPagination()
        page = paginator.paginate_queryset(
            interviews,
            request,
            view=self
        )

        serializer = InterviewSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# Update an interview
class UpdateInterviewView(APIView):

    permission_classes = [IsCompanyRecruiter]

    def patch(self, request, pk):

        interview = get_object_or_404(
            Interview.objects.select_related("application__job__company"),
            id=pk
        )

        company = interview.application.job.company

        recruiter = CompanyMember.objects.filter(
            company=company,
            user=request.user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()

        if not recruiter:
            return Response(
                {"error": "You cannot update this interview."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = InterviewSerializer(
            interview,
            data=request.data,
            partial=True
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        interviewer_id = serializer.validated_data.get(
            "interviewer",
            interview.interviewer
        ).id

        # Check interviewer belongs to the same company
        valid_interviewer = CompanyMember.objects.filter(
            company=company,
            user_id=interviewer_id,
            role_in_company="INTERVIEWER"
        ).exists()

        if not valid_interviewer:
            return Response(
                {"error": "Interviewer must belong to the same company."},
                status=status.HTTP_400_BAD_REQUEST
            )

        scheduled_at = serializer.validated_data.get(
            "scheduled_at",
            interview.scheduled_at
        )

        duration = serializer.validated_data.get(
            "duration_minutes",
            interview.duration_minutes
        )

        new_end = scheduled_at + timedelta(minutes=duration)

        existing_interviews = Interview.objects.filter(
            interviewer_id=interviewer_id,
            status="Scheduled"
        ).exclude(id=pk)

        for existing in existing_interviews:

            existing_end = (
                existing.scheduled_at
                + timedelta(minutes=existing.duration_minutes)
            )

            if scheduled_at < existing_end and new_end > existing.scheduled_at:
                return Response(
                    {"error": "Interviewer already has an overlapping interview."},
                    status=status.HTTP_409_CONFLICT
                )

        interview = serializer.save()

        return Response(
            InterviewSerializer(interview).data,
            status=status.HTTP_200_OK
        )


# Cancel an interview
class CancelInterviewView(APIView):

    permission_classes = [IsCompanyRecruiter]

    def post(self, request, pk):

        interview = get_object_or_404(
            Interview.objects.select_related("application__job__company"),
            id=pk
        )

        company = interview.application.job.company

        recruiter = CompanyMember.objects.filter(
            company=company,
            user=request.user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()

        if not recruiter:
            return Response(
                {"error": "You cannot cancel this interview."},
                status=status.HTTP_403_FORBIDDEN
            )

        if interview.status == "Completed":
            return Response(
                {"error": "Completed interviews cannot be cancelled."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if interview.status == "Cancelled":
            return Response(
                {"error": "Interview is already cancelled."},
                status=status.HTTP_400_BAD_REQUEST
            )

        interview.status = "Cancelled"
        interview.save(update_fields=["status"])

        return Response(
            {"message": "Interview cancelled successfully."},
            status=status.HTTP_200_OK
        )


# Submit interview feedback
class SubmitInterviewFeedbackView(APIView):

    permission_classes = [IsCompanyInterviewer]

    def post(self, request, pk):

        interview = get_object_or_404(
            Interview,
            id=pk
        )

        # Only assigned interviewer can submit feedback
        if interview.interviewer != request.user:
            return Response(
                {"error": "You are not assigned to this interview."},
                status=status.HTTP_403_FORBIDDEN
            )

        if interview.status != "Scheduled":
            return Response(
                {"error": "Feedback can only be submitted for scheduled interviews."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check whether feedback already exists
        if InterviewFeedback.objects.filter(
            interview=interview
        ).exists():
            return Response(
                {"error": "Feedback has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = InterviewFeedbackSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        feedback = serializer.save(
            interview=interview
        )

        interview.status = "Completed"
        interview.save(update_fields=["status"])

        return Response(
            InterviewFeedbackSerializer(feedback).data,
            status=status.HTTP_201_CREATED
        )


# Create an offer for an application
class CreateOfferView(APIView):

    permission_classes = [IsCompanyRecruiter]

    def post(self, request, pk):

        application = get_object_or_404(
            Application.objects.select_related("job__company"),
            id=pk
        )

        company = application.job.company

        # Check whether recruiter belongs to this company
        recruiter = CompanyMember.objects.filter(
            company=company,
            user=request.user,
            role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
        ).exists()

        if not recruiter:
            return Response(
                {"error": "You cannot create an offer for this application."},
                status=status.HTTP_403_FORBIDDEN
            )

        # At least one interview must be completed
        completed_interview = Interview.objects.filter(
            application=application,
            status="Completed"
        ).exists()

        if not completed_interview:
            return Response(
                {"error": "At least one completed interview is required before creating an offer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Prevent multiple pending offers
        pending_offer = Offer.objects.filter(
            application=application,
            status="Pending"
        ).exists()

        if pending_offer:
            return Response(
                {"error": "A pending offer already exists for this application."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = OfferSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        expires_at = serializer.validated_data["expires_at"]

        if expires_at <= timezone.now():
            return Response(
                {"error": "Offer expiry date must be in the future."},
                status=status.HTTP_400_BAD_REQUEST
            )

        offer = serializer.save(
            application=application
        )

        return Response(
            OfferSerializer(offer).data,
            status=status.HTTP_201_CREATED
        )


# List offers of logged-in candidate
class MyOffersView(APIView):

    permission_classes = [IsCandidate]

    def get(self, request):

        offers = Offer.objects.filter(
            application__candidate=request.user
        ).order_by("-id")

        paginator = InterviewPagination()
        page = paginator.paginate_queryset(
            offers,
            request,
            view=self
        )

        serializer = OfferSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# Candidate accepts or declines an offer
class RespondToOfferView(APIView):

    permission_classes = [IsCandidate]

    def post(self, request, pk):

        offer = get_object_or_404(
            Offer.objects.select_related("application"),
            id=pk,
            application__candidate=request.user
        )

        if offer.status != "Pending":
            return Response(
                {"error": "This offer is no longer pending."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if offer.expires_at <= timezone.now():
            offer.status = "Expired"
            offer.save(update_fields=["status"])

            return Response(
                {"error": "This offer has expired."},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_status = request.data.get("status")

        if response_status not in ["Accepted", "Declined"]:
            return Response(
                {"error": "Status must be Accepted or Declined."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            old_application_status = offer.application.status

            offer.status = response_status
            offer.save(update_fields=["status"])

            if response_status == "Accepted":

                application = offer.application

                application.status = "Hired"
                application.save(update_fields=["status"])

                ApplicationStatusHistory.objects.create(
                    application=application,
                    old_status=old_application_status,
                    new_status="Hired",
                    changed_by=request.user,
                    note="Candidate accepted the job offer."
                )

        return Response(
            {
                "message": f"Offer {response_status.lower()} successfully.",
                "offer": OfferSerializer(offer).data
            },
            status=status.HTTP_200_OK
        )
