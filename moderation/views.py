
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from .models import Report
from .serializers import ReportSerializer
from .permissions import IsModerator
from .pagination import ReportPagination


# 1. Submit a report
class CreateReportView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = ReportSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(reporter=request.user)

            return Response(
                {
                    "message": "Report submitted successfully.",
                    "report": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# 2. View all reports (Moderator only)
class ReportListView(APIView):

    permission_classes = [IsModerator]

    def get(self, request):

        reports = Report.objects.select_related(
            "reporter",
            "resolved_by"
        ).all()

        paginator = ReportPagination()

        page = paginator.paginate_queryset(
            reports,
            request,
            view=self
        )

        serializer = ReportSerializer(page, many=True)

        return paginator.get_paginated_response(
            serializer.data
        )


# 3. Resolve or dismiss a report (Moderator only)
class ResolveReportView(APIView):

    permission_classes = [IsModerator]

    def post(self, request, pk):

        report = get_object_or_404(Report, pk=pk)

        new_status = request.data.get(
            "status",
            Report.Status.RESOLVED
        )

        allowed_statuses = [
            Report.Status.RESOLVED,
            Report.Status.DISMISSED
        ]

        if new_status not in allowed_statuses:
            return Response(
                {
                    "error": "Status must be RESOLVED or DISMISSED."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if report.status != Report.Status.PENDING:
            return Response(
                {
                    "error": "This report has already been handled."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        report.status = new_status
        report.resolved_by = request.user

        report.save(
            update_fields=["status", "resolved_by"]
        )

        return Response(
            {
                "message": "Report handled successfully.",
                "report": ReportSerializer(report).data
            },
            status=status.HTTP_200_OK
        )
