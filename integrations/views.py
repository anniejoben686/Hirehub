
from rest_framework import generics, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django_filters.rest_framework import DjangoFilterBackend

from .models import ExternalJob
from .serializers import ExternalJobSerializer
from .services import get_countries, get_exchange_rates


class ExternalJobListAPIView(generics.ListAPIView):

    queryset = ExternalJob.objects.select_related("category").all()
    serializer_class = ExternalJobSerializer
    permission_classes = [AllowAny]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
        DjangoFilterBackend,
    ]

    search_fields = [
        "title",
        "company_name",
        "location",
        "description",
    ]

    filterset_fields = [
        "source",
        "job_type",
        "category",
    ]

    ordering_fields = [
        "published_at",
        "imported_at",
        "title",
    ]

    ordering = ["-published_at"]


class CountriesAPIView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):

        try:
            countries = get_countries()

            return Response({
                "count": len(countries),
                "results": countries,
            })

        except Exception:
            return Response(
                {
                    "error": "Country service is currently unavailable."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )


class ExchangeRatesAPIView(APIView):

    permission_classes = [AllowAny]

    def get(self, request):

        base_currency = request.query_params.get(
            "base_currency",
            "INR"
        ).upper()

        if len(base_currency) != 3 or not base_currency.isalpha():
            return Response(
                {"error": "Provide a valid three-letter base currency code."},
                status=status.HTTP_400_BAD_REQUEST
            )

        data = get_exchange_rates(base_currency)

        if data is None:
            return Response(
                {
                    "base_currency": base_currency,
                    "conversion_available": False,
                    "message": "Exchange rate service is unavailable."
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response({
            "base_currency": base_currency,
            "conversion_available": True,
            "rates": data.get("rates", {}),
            "last_updated": data.get("time_last_update_utc"),
        })
