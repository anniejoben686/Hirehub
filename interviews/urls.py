
from django.urls import path

from .views import (
    InterviewListView,
    UpdateInterviewView,
    CancelInterviewView,
    SubmitInterviewFeedbackView,
    MyOffersView,
    RespondToOfferView,
)


urlpatterns = [
    # List interviews
    path(
        "",
        InterviewListView.as_view(),
        name="interview-list"
    ),

    # Update interview
    path(
        "<int:pk>/",
        UpdateInterviewView.as_view(),
        name="update-interview"
    ),

    # Cancel interview
    path(
        "<int:pk>/cancel/",
        CancelInterviewView.as_view(),
        name="cancel-interview"
    ),

    # Submit interview feedback
    path(
        "<int:pk>/feedback/",
        SubmitInterviewFeedbackView.as_view(),
        name="submit-interview-feedback"
    ),

    # List my offers
    path(
        "offers/my/",
        MyOffersView.as_view(),
        name="my-offers"
    ),

    # Accept or decline an offer
    path(
        "offers/<int:pk>/respond/",
        RespondToOfferView.as_view(),
        name="respond-to-offer"
    ),
]
