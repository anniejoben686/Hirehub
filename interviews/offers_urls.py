
from django.urls import path

from .views import (
    MyOffersView,
    RespondToOfferView,
)

urlpatterns = [
    path("my/", MyOffersView.as_view(), name="my-offers"),

    path("<int:pk>/respond/", RespondToOfferView.as_view(), name="respond-to-offer"),
]
