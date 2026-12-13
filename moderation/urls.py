
from django.urls import path

from .views import (
    CreateReportView,
    ReportListView,
    ResolveReportView,
)

urlpatterns = [
    path(
        "reports/",
        CreateReportView.as_view(),
        name="create-report"
    ),
    path(
        "moderation/reports/",
        ReportListView.as_view(),
        name="moderation-reports"
    ),
    path(
        "moderation/reports/<int:pk>/resolve/",
        ResolveReportView.as_view(),
        name="resolve-report"
    ),
]
