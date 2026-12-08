
from django.urls import path

from .views import (
    MyApplicationsView,
    JobApplicationsListView,
    ApplicationDetailView,
    ApplicationHistoryView,
    WithdrawApplicationView,
    UpdateApplicationStatusView,
    BulkUpdateApplicationStatusView,
)

urlpatterns = [
    path(
        "my/",
        MyApplicationsView.as_view(),
        name="my-applications"
    ),

    path(
        "<int:pk>/",
        ApplicationDetailView.as_view(),
        name="application-detail"
    ),

    path(
        "<int:pk>/history/",
        ApplicationHistoryView.as_view(),
        name="application-history"
    ),

    path(
        "<int:pk>/withdraw/",
        WithdrawApplicationView.as_view(),
        name="withdraw-application"
    ),

    path(
        "<int:pk>/status/",
        UpdateApplicationStatusView.as_view(),
        name="update-application-status"
    ),

    path(
        "jobs/<int:job_id>/applications/",
        JobApplicationsListView.as_view(),
        name="job-applications"
    ),

    path(
        "jobs/<int:job_id>/applications/bulk-status/",
        BulkUpdateApplicationStatusView.as_view(),
        name="bulk-update-application-status"
    ),
]
