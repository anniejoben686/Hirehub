
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from django.db import transaction

from accounts.permissions import HasPermission
from jobs.models import Job

from .models import Application, ApplicationStatusHistory
from .serializers import (
    ApplicationSerializer,
    ApplicationStatusHistorySerializer
)


# Get applications belonging to the logged-in candidate
class MyApplicationsView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.view")
    ]

    def get(self, request):

        applications = Application.objects.filter(
            candidate=request.user
        ).order_by("-applied_at")

        serializer = ApplicationSerializer(
            applications,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# Get all applications for a particular job
class JobApplicationsListView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.view")
    ]

    def get(self, request, job_id):

        job = Job.objects.filter(id=job_id).first()

        if not job:
            return Response(
                {"error": "Job not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        applications = Application.objects.filter(
            job=job
        ).order_by("-applied_at")

        serializer = ApplicationSerializer(
            applications,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# Get status history of an application
class ApplicationHistoryView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.view")
    ]

    def get(self, request, pk):

        application = Application.objects.filter(
            id=pk,
            candidate=request.user
        ).first()

        if not application:
            return Response(
                {"error": "Application not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        history = ApplicationStatusHistory.objects.filter(
            application=application
        ).order_by("-changed_at")

        serializer = ApplicationStatusHistorySerializer(
            history,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# Withdraw an application
class WithdrawApplicationView(APIView):

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.withdraw")
    ]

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

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.update_status")
    ]

    def patch(self, request, pk):

        application = Application.objects.filter(
            id=pk
        ).first()

        if not application:
            return Response(
                {"error": "Application not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        new_status = request.data.get("status")

        if not new_status:
            return Response(
                {"error": "Status is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        valid_statuses = [
            "Applied",
            "Screening",
            "Shortlisted",
            "Interview",
            "Offered",
            "Hired",
            "Rejected",
            "Withdrawn"
        ]

        if new_status not in valid_statuses:
            return Response(
                {"error": "Invalid application status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_status = application.status

        allowed_transitions = {
            "Applied": ["Screening", "Rejected"],
            "Screening": ["Shortlisted", "Rejected"],
            "Shortlisted": ["Interview", "Rejected"],
            "Interview": ["Offered", "Rejected"],
            "Offered": ["Hired", "Rejected"],
            "Hired": [],
            "Rejected": [],
            "Withdrawn": []
        }

        if new_status not in allowed_transitions[old_status]:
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

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.update_status")
    ]

    def post(self, request, job_id):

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

        valid_statuses = [
            "Applied",
            "Screening",
            "Shortlisted",
            "Interview",
            "Offered",
            "Hired",
            "Rejected",
            "Withdrawn"
        ]

        if new_status not in valid_statuses:
            return Response(
                {"error": "Invalid application status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        allowed_transitions = {
            "Applied": ["Screening", "Rejected"],
            "Screening": ["Shortlisted", "Rejected"],
            "Shortlisted": ["Interview", "Rejected"],
            "Interview": ["Offered", "Rejected"],
            "Offered": ["Hired", "Rejected"],
            "Hired": [],
            "Rejected": [],
            "Withdrawn": []
        }

        with transaction.atomic():

            applications = list(
                Application.objects.select_for_update().filter(
                    job_id=job_id,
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

                if new_status not in allowed_transitions[application.status]:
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

    permission_classes = [
        IsAuthenticated,
        HasPermission("applications.view")
    ]

    def get(self, request, pk):

        application = Application.objects.filter(
            id=pk
        ).first()

        if not application:
            return Response(
                {"error": "Application not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ApplicationSerializer(application)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )