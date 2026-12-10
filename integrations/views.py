
import math

from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .models import ExternalJob
from .serializers import ExternalJobSerializer
from .services import get_countries, get_exchange_rates, import_remotive_jobs, convert_salary
from jobs.permissions import IsPlatformAdmin


class IntegrationPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class ExternalJobListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        jobs = ExternalJob.objects.select_related("category").all()
        for field in ("source", "job_type", "category"):
            value = request.query_params.get(field)
            if value:
                jobs = jobs.filter(**{field: value})
        search = request.query_params.get("search")
        if search:
            jobs = jobs.filter(Q(title__icontains=search) | Q(company_name__icontains=search) | Q(location__icontains=search))
        ordering = request.query_params.get("ordering", "-published_at")
        allowed = {"published_at", "-published_at", "imported_at", "-imported_at", "title", "-title"}
        jobs = jobs.order_by(ordering if ordering in allowed else "-published_at")
        paginator = IntegrationPagination()
        page = paginator.paginate_queryset(jobs, request)
        return paginator.get_paginated_response(ExternalJobSerializer(page, many=True).data)


class ImportRemotiveJobsAPIView(APIView):
    permission_classes = [IsPlatformAdmin]

    def post(self, request):
        try:
            limit = int(request.data.get("limit", 50))
            if limit < 1 or limit > 100:
                raise ValueError
        except (TypeError, ValueError):
            return Response({"detail": "limit must be an integer between 1 and 100."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = import_remotive_jobs(category=request.data.get("category") or None, limit=limit)
        except Exception:
            return Response({"detail": "Remotive is currently unavailable."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(result, status=status.HTTP_200_OK)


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

        payload = {
            "base_currency": base_currency,
            "conversion_available": True,
            "rates": data.get("rates", {}),
            "last_updated": data.get("time_last_update_utc"),
        }
        amount = request.query_params.get("amount")
        target = request.query_params.get("to_currency")
        if amount is not None or target is not None:
            if amount is None or target is None:
                return Response({"error": "Provide both amount and to_currency for salary conversion."}, status=status.HTTP_400_BAD_REQUEST)
            try:
                amount = float(amount)
                if amount < 0 or not math.isfinite(amount):
                    raise ValueError
            except (TypeError, ValueError):
                return Response({"error": "amount must be a non-negative number."}, status=status.HTTP_400_BAD_REQUEST)
            target = target.upper()
            if len(target) != 3 or not target.isalpha():
                return Response({"error": "to_currency must be a three-letter currency code."}, status=status.HTTP_400_BAD_REQUEST)
            converted = convert_salary(amount, base_currency, target)
            if converted is None:
                return Response({"error": "The requested currency conversion is unavailable."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            payload["conversion"] = {
                "amount": amount,
                "from_currency": base_currency,
                "to_currency": target,
                "converted_amount": converted,
            }
        return Response(payload)
