
from django.urls import path

from .views import (
    ExternalJobListAPIView,
    CountriesAPIView,
    ExchangeRatesAPIView,
    ImportRemotiveJobsAPIView,
)

urlpatterns = [
    path(
        "external-jobs/",
        ExternalJobListAPIView.as_view(),
        name="external-jobs"
    ),
    path("external-jobs/import/", ImportRemotiveJobsAPIView.as_view(), name="external-job-import"),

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
