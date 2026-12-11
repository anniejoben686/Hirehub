
from django.urls import path

from .views import (
    InterviewListView,
    UpdateInterviewView,
    CancelInterviewView,
    SubmitInterviewFeedbackView,
)

urlpatterns = [
    path("", InterviewListView.as_view(), name="interview-list"),

    path("<int:pk>/", UpdateInterviewView.as_view(), name="update-interview"),

    path("<int:pk>/cancel/", CancelInterviewView.as_view(), name="cancel-interview"),

    path("<int:pk>/feedback/", SubmitInterviewFeedbackView.as_view(), name="submit-interview-feedback"),
]
