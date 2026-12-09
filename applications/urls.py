
from django.urls import path

from .views import (
    MyApplicationsView,
    ApplicationDetailView,
    ApplicationHistoryView,
    WithdrawApplicationView,
    UpdateApplicationStatusView,
    JobApplicationsListView,
    BulkUpdateApplicationStatusView,
)

from interviews.views import (
    ScheduleInterviewView,
    CreateOfferView,
)


urlpatterns = [
    # My applications
    path(
        "my/",
        MyApplicationsView.as_view(),
        name="my-applications"
    ),

    # Application details
    path(
        "<int:pk>/",
        ApplicationDetailView.as_view(),
        name="application-detail"
    ),

    # Application history
    path(
        "<int:pk>/history/",
        ApplicationHistoryView.as_view(),
        name="application-history"
    ),

    # Withdraw application
    path(
        "<int:pk>/withdraw/",
        WithdrawApplicationView.as_view(),
        name="withdraw-application"
    ),

    # Update application status
    path(
        "<int:pk>/status/",
        UpdateApplicationStatusView.as_view(),
        name="update-application-status"
    ),

    # Job applications list
    path(
        "jobs/<int:job_id>/applications/",
        JobApplicationsListView.as_view(),
        name="job-applications"
    ),

    # Bulk update application status
    path(
        "jobs/<int:job_id>/applications/bulk-status/",
        BulkUpdateApplicationStatusView.as_view(),
        name="bulk-update-application-status"
    ),

    # Schedule interview
    path(
        "<int:pk>/interviews/",
        ScheduleInterviewView.as_view(),
        name="schedule-interview"
    ),

    # Create offer
    path(
        "<int:pk>/offer/",
        CreateOfferView.as_view(),
        name="create-offer"
    ),
]
