
from django.urls import path

from .views import (
    CloseJobView,
    JobDetailView,
    JobListCreateView,
    PublishJobView,
    SimilarJobsView,
)

urlpatterns = [
    path("", JobListCreateView.as_view(), name="job-list-create"),
    path("<int:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("<int:pk>/publish/", PublishJobView.as_view(), name="job-publish"),
    path("<int:pk>/close/", CloseJobView.as_view(), name="job-close"),
    path("<int:pk>/similar/", SimilarJobsView.as_view(), name="job-similar"),
]
