
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Avg
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .filters import ApplicationFilter

from jobs.models import Job

from .models import Application, ApplicationStatusHistory
from .serializers import (
    ApplicationSerializer,
    ApplicationStatusHistorySerializer
)

from .permissions import (
    IsCandidate,
    IsRecruiter,
    IsCandidateOrRecruiter,
)

from .pagination import ApplicationPagination


# Allowed application status transitions
ALLOWED_TRANSITIONS = {
    "Applied": ["Screening", "Rejected"],
    "Screening": ["Shortlisted", "Rejected"],
    "Shortlisted": ["Interview", "Rejected"],
    "Interview": ["Offered", "Rejected"],
    "Offered": ["Hired", "Rejected"],
    "Hired": [],
    "Rejected": [],
    "Withdrawn": []
}

VALID_STATUSES = [
    "Applied",
    "Screening",
    "Shortlisted",
    "Interview",
    "Offered",
    "Hired",
    "Rejected",
    "Withdrawn"
]


# Get applications belonging to the logged-in candidate
class MyApplicationsView(APIView):

    permission_classes = [IsCandidate]

    def get(self, request):

        applications = Application.objects.filter(
            candidate=request.user
        ).order_by("-applied_at")

        paginator = ApplicationPagination()
        page = paginator.paginate_queryset(
            applications,
            request,
            view=self
        )

        serializer = ApplicationSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# Apply for a job
class ApplyJobView(APIView):

    permission_classes = [IsCandidate]

    def post(self, request, job_id):

        job = get_object_or_404(Job, id=job_id)

        # Check whether the job is published
        if job.status != Job.Status.PUBLISHED:
            return Response(
                {"error": "This job is not accepting applications."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check whether the deadline has passed
        if job.deadline < timezone.localdate():
            return Response(
                {"error": "The application deadline has passed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Prevent duplicate applications
        if Application.objects.filter(
            job=job,
            candidate=request.user
        ).exists():
            return Response(
                {"error": "You have already applied for this job."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Use uploaded resume, otherwise use profile resume
        profile = getattr(request.user, "candidate_profile", None)

        profile_resume = (
            profile.resume
            if profile and profile.resume
            else None
        )

        uploaded_resume = request.FILES.get("resume")
        resume = uploaded_resume or profile_resume

        serializer = ApplicationSerializer(data=request.data)

        if serializer.is_valid():

            try:
                with transaction.atomic():

                    application = serializer.save(
                        job=job,
                        candidate=request.user,
                        resume=resume
                    )

                    # Create initial application history
                    ApplicationStatusHistory.objects.create(
                        application=application,
                        old_status="",
                        new_status="Applied",
                        changed_by=request.user,
                        note="Application submitted."
                    )

            except IntegrityError:
                return Response(
                    {"error": "You have already applied for this job."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            return Response(
                ApplicationSerializer(application).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# Get all applications for a particular job

class JobApplicationsListView(APIView):

    permission_classes = [IsRecruiter]

    def get(self, request, job_id):

        job = get_object_or_404(Job, id=job_id)

        self.check_object_permissions(request, job)

        applications = Application.objects.filter(
            job=job
        ).annotate(
            average_interview_rating=Avg(
                "interviews__feedback__rating"
            )
        ).order_by("-applied_at")

        # Apply custom filters
        filter_backend = DjangoFilterBackend()
        applications = filter_backend.filter_queryset(
            request, applications, self
        )

        # Search candidate name
        search_backend = SearchFilter()
        applications = search_backend.filter_queryset(
            request, applications, self
        )

        # Apply ordering
        ordering_backend = OrderingFilter()
        applications = ordering_backend.filter_queryset(
            request, applications, self
        )

        # Apply pagination
        paginator = ApplicationPagination()

        page = paginator.paginate_queryset(
            applications,
            request,
            view=self
        )

        serializer = ApplicationSerializer(
            page,
            many=True,
            context={"request": request}
        )

        return paginator.get_paginated_response(serializer.data)

    filterset_class = ApplicationFilter

    search_fields = [
        "candidate__first_name",
        "candidate__last_name",
    ]

    ordering_fields = [
        "applied_at",
        "average_interview_rating",
    ]



# Get status history of an application
class ApplicationHistoryView(APIView):

    permission_classes = [IsCandidateOrRecruiter]

    def get(self, request, pk):

        application = get_object_or_404(
            Application,
            id=pk
        )

        self.check_object_permissions(request, application)

        history = ApplicationStatusHistory.objects.filter(
            application=application
        ).order_by("-changed_at")

        paginator = ApplicationPagination()
        page = paginator.paginate_queryset(
            history,
            request,
            view=self
        )

        serializer = ApplicationStatusHistorySerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# Withdraw an application
class WithdrawApplicationView(APIView):

    permission_classes = [IsCandidate]

    def post(self, request, pk):

        application = Application.objects.filter(
            id=pk,
            candidate=request.user
        ).first()

        if not application:
            return Response(
                {"error": "Application not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if application.status in ["Offered", "Hired"]:
            return Response(
                {"error": "You cannot withdraw this application."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if application.status in ["Rejected", "Withdrawn"]:
            return Response(
                {"error": "This application cannot be withdrawn."},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_status = application.status

        application.status = "Withdrawn"
        application.save(update_fields=["status"])

        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status="Withdrawn",
            changed_by=request.user,
            note="Application withdrawn by candidate."
        )

        return Response(
            {"message": "Application withdrawn successfully."},
            status=status.HTTP_200_OK
        )


# Update application status
class UpdateApplicationStatusView(APIView):

    permission_classes = [IsRecruiter]

    def patch(self, request, pk):

        application = get_object_or_404(
            Application,
            id=pk
        )

        self.check_object_permissions(request, application)

        new_status = request.data.get("status")

        if not new_status:
            return Response(
                {"error": "Status is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_status not in VALID_STATUSES:
            return Response(
                {"error": "Invalid application status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_status = application.status

        if new_status not in ALLOWED_TRANSITIONS[old_status]:
            return Response(
                {
                    "error": (
                        f"Cannot change status from "
                        f"{old_status} to {new_status}."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        application.status = new_status
        application.save(update_fields=["status"])

        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=request.user,
            note=request.data.get("note", "")
        )

        return Response(
            {
                "message": "Application status updated successfully.",
                "old_status": old_status,
                "new_status": new_status
            },
            status=status.HTTP_200_OK
        )


# Bulk update application statuses
class BulkUpdateApplicationStatusView(APIView):

    permission_classes = [IsRecruiter]

    def post(self, request, job_id):

        job = get_object_or_404(
            Job,
            id=job_id
        )

        self.check_object_permissions(request, job)

        application_ids = request.data.get("application_ids")
        new_status = request.data.get("status")
        note = request.data.get("note", "")

        if not isinstance(application_ids, list) or not application_ids:
            return Response(
                {"error": "Application IDs are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(application_ids) != len(set(application_ids)):
            return Response(
                {"error": "Duplicate application IDs are not allowed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_status not in VALID_STATUSES:
            return Response(
                {"error": "Invalid application status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            applications = list(
                Application.objects.select_for_update().filter(
                    job=job,
                    id__in=application_ids
                )
            )

            if len(applications) != len(application_ids):
                return Response(
                    {
                        "error": (
                            "One or more applications were not found "
                            "for this job."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate every application before updating any
            for application in applications:

                if new_status not in ALLOWED_TRANSITIONS[application.status]:
                    return Response(
                        {
                            "error": (
                                f"Cannot change application "
                                f"{application.id} from "
                                f"{application.status} to {new_status}."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

            # Update all applications and create history
            for application in applications:

                old_status = application.status

                application.status = new_status
                application.save(update_fields=["status"])

                ApplicationStatusHistory.objects.create(
                    application=application,
                    old_status=old_status,
                    new_status=new_status,
                    changed_by=request.user,
                    note=note
                )

        return Response(
            {
                "message": "Applications updated successfully.",
                "updated_count": len(applications),
                "new_status": new_status
            },
            status=status.HTTP_200_OK
        )


# Get details of a single application
class ApplicationDetailView(APIView):

    permission_classes = [IsCandidateOrRecruiter]

    def get(self, request, pk):

        application = get_object_or_404(
            Application,
            id=pk
        )

        self.check_object_permissions(request, application)

        serializer = ApplicationSerializer(application)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
