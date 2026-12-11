
from django.urls import path

from .views import (
    CloseJobView,
    JobDetailView,
    JobListCreateView,
    PublishJobView,
    SimilarJobsView,
)

from applications.views import (
     ApplyJobView,
    JobApplicationsListView,
    BulkUpdateApplicationStatusView,
)

urlpatterns = [
    path("", JobListCreateView.as_view(), name="job-list-create"),
    path("<int:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("<int:pk>/publish/", PublishJobView.as_view(), name="job-publish"),
    path("<int:pk>/close/", CloseJobView.as_view(), name="job-close"),
    path("<int:pk>/similar/", SimilarJobsView.as_view(), name="job-similar"),

    # Application management endpoints
    path(
        "<int:job_id>/applications/",
        JobApplicationsListView.as_view(),
        name="job-applications",
    ),
    path(
        "<int:job_id>/applications/bulk-status/",
        BulkUpdateApplicationStatusView.as_view(),
        name="bulk-update-application-status",
    ),

    path(
    "<int:job_id>/apply/",
    ApplyJobView.as_view(),
    name="apply-job",
    ),
]
