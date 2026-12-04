
from django.urls import path

from .views import (
    ExternalJobListAPIView,
    CountriesAPIView,
    ExchangeRatesAPIView,
)

urlpatterns = [
    path(
        "external-jobs/",
        ExternalJobListAPIView.as_view(),
        name="external-jobs"
    ),

    path(
        "utils/countries/",
        CountriesAPIView.as_view(),
        name="countries"
    ),

    path(
        "utils/exchange-rates/",
        ExchangeRatesAPIView.as_view(),
        name="exchange-rates"
    ),
]
