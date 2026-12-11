
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase, APIRequestFactory, force_authenticate
from rest_framework import status

from accounts.models import User
from jobs.models import Category
from integrations.models import CountryCache, ExchangeRateCache, ExternalJob
from integrations.services import (
    get_countries,
    is_valid_country_code,
    get_exchange_rates,
    convert_salary,
    import_remotive_jobs,
)
from integrations.views import (
    CountriesAPIView,
    ExchangeRatesAPIView,
    ExternalJobListAPIView,
    ImportRemotiveJobsAPIView,
)


# ==========================================================
# SERVICE TESTS
# ==========================================================

class IntegrationServiceTests(TestCase):

    def test_get_countries_from_api(self):
        countries = [
            {"name": {"common": "India"}, "cca2": "IN"},
            {"name": {"common": "United States"}, "cca2": "US"},
        ]

        with patch("integrations.services.fetch_json", return_value=countries):
            result = get_countries()

        self.assertEqual(result, countries)
        self.assertTrue(CountryCache.objects.exists())

    def test_country_cache_is_used(self):
        countries = [{"name": {"common": "India"}, "cca2": "IN"}]
        CountryCache.objects.create(data=countries)

        with patch("integrations.services.fetch_json") as mock_fetch:
            result = get_countries()

        self.assertEqual(result, countries)
        mock_fetch.assert_not_called()

    def test_expired_country_cache_refreshes(self):
        old_countries = [{"cca2": "IN"}]
        new_countries = [{"cca2": "IN"}, {"cca2": "US"}]

        cache = CountryCache.objects.create(data=old_countries)
        CountryCache.objects.filter(pk=cache.pk).update(
            fetched_at=timezone.now() - timedelta(hours=13)
        )

        with patch("integrations.services.fetch_json", return_value=new_countries):
            result = get_countries()

        self.assertEqual(result, new_countries)

    def test_country_api_failure_uses_old_cache(self):
        countries = [{"cca2": "IN"}]
        CountryCache.objects.create(data=countries)

        with patch(
            "integrations.services.fetch_json",
            side_effect=Exception("API unavailable"),
        ):
            # get_countries catches requests.RequestException specifically.
            # Use a RequestException to test the fallback.
            import requests

        with patch(
            "integrations.services.fetch_json",
            side_effect=requests.RequestException("API unavailable"),
        ):
            result = get_countries()

        self.assertEqual(result, countries)

    def test_valid_country_code(self):
        countries = [
            {"cca2": "IN"},
            {"cca2": "US"},
        ]

        with patch("integrations.services.fetch_json", return_value=countries):
            self.assertTrue(is_valid_country_code("IN"))
            self.assertTrue(is_valid_country_code("us"))
            self.assertFalse(is_valid_country_code("XX"))

    def test_get_exchange_rates_from_api(self):
        exchange_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }

        with patch(
            "integrations.services.fetch_json",
            return_value=exchange_data,
        ):
            result = get_exchange_rates("INR")

        self.assertEqual(result, exchange_data)
        self.assertTrue(
            ExchangeRateCache.objects.filter(base_currency="INR").exists()
        )

    def test_exchange_rate_cache_is_used(self):
        exchange_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }
        ExchangeRateCache.objects.create(
            base_currency="INR",
            data=exchange_data,
        )

        with patch("integrations.services.fetch_json") as mock_fetch:
            result = get_exchange_rates("INR")

        self.assertEqual(result, exchange_data)
        mock_fetch.assert_not_called()

    def test_expired_exchange_cache_refreshes(self):
        old_data = {"result": "success", "rates": {"INR": 1}}
        new_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }

        cache = ExchangeRateCache.objects.create(
            base_currency="INR",
            data=old_data,
        )
        ExchangeRateCache.objects.filter(pk=cache.pk).update(
            fetched_at=timezone.now() - timedelta(hours=13)
        )

        with patch(
            "integrations.services.fetch_json",
            return_value=new_data,
        ):
            result = get_exchange_rates("INR")

        self.assertEqual(result, new_data)

    def test_exchange_api_failure_uses_old_cache(self):
        import requests

        old_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }
        ExchangeRateCache.objects.create(
            base_currency="INR",
            data=old_data,
        )

        with patch(
            "integrations.services.fetch_json",
            side_effect=requests.RequestException("API unavailable"),
        ):
            result = get_exchange_rates("INR")

        self.assertEqual(result, old_data)

    def test_exchange_api_failure_without_cache(self):
        import requests

        with patch(
            "integrations.services.fetch_json",
            side_effect=requests.RequestException("API unavailable"),
        ):
            result = get_exchange_rates("INR")

        self.assertIsNone(result)

    def test_convert_salary(self):
        exchange_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }

        with patch(
            "integrations.services.get_exchange_rates",
            return_value=exchange_data,
        ):
            result = convert_salary(1000, "INR", "USD")

        self.assertEqual(result, 12.0)

    def test_convert_salary_same_currency(self):
        result = convert_salary(1000, "INR", "INR")
        self.assertEqual(result, 1000)

    def test_convert_salary_without_exchange_rate(self):
        with patch(
            "integrations.services.get_exchange_rates",
            return_value=None,
        ):
            result = convert_salary(1000, "INR", "USD")

        self.assertIsNone(result)

    def test_import_remotive_jobs(self):
        remote_jobs = {
            "jobs": [
                {
                    "id": 101,
                    "title": "Python Developer",
                    "company_name": "Example Company",
                    "category": "Software Development",
                    "job_type": "full_time",
                    "candidate_required_location": "Worldwide",
                    "salary": "$1000",
                    "url": "https://example.com/jobs/101",
                    "publication_date": "2026-12-10T10:00:00Z",
                }
            ]
        }

        with patch(
            "integrations.services.fetch_json",
            return_value=remote_jobs,
        ):
            result = import_remotive_jobs(limit=50)

        self.assertEqual(result["imported"], 1)
        self.assertEqual(result["skipped"], 0)
        self.assertEqual(ExternalJob.objects.count(), 1)

        job = ExternalJob.objects.first()
        self.assertEqual(job.title, "Python Developer")
        self.assertEqual(job.source, "remotive")

    def test_duplicate_remotive_jobs_are_skipped(self):
        ExternalJob.objects.create(
            source="remotive",
            external_id="101",
            title="Python Developer",
            company_name="Example Company",
            url="https://example.com/jobs/101",
        )

        remote_jobs = {
            "jobs": [
                {
                    "id": 101,
                    "title": "Python Developer",
                    "company_name": "Example Company",
                    "url": "https://example.com/jobs/101",
                }
            ]
        }

        with patch(
            "integrations.services.fetch_json",
            return_value=remote_jobs,
        ):
            result = import_remotive_jobs()

        self.assertEqual(result["imported"], 0)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(ExternalJob.objects.count(), 1)

    def test_invalid_remotive_jobs_are_skipped(self):
        remote_jobs = {
            "jobs": [
                {
                    "title": "Job without an ID",
                    "company_name": "Example",
                    "url": "https://example.com/job",
                },
                {
                    "id": 102,
                    "title": "Job without URL",
                    "company_name": "Example",
                    "url": "",
                },
            ]
        }

        with patch(
            "integrations.services.fetch_json",
            return_value=remote_jobs,
        ):
            result = import_remotive_jobs()

        self.assertEqual(result["imported"], 0)
        self.assertEqual(result["skipped"], 2)


# ==========================================================
# API TESTS
# ==========================================================

class IntegrationAPITests(APITestCase):

    def setUp(self):
        self.factory = APIRequestFactory()

        self.admin_user = User.objects.create_user(
            email="admin@example.com",
            password="TestPassword123",
            first_name="Admin",
            last_name="User",
            is_staff=True,
        )

        self.normal_user = User.objects.create_user(
            email="user@example.com",
            password="TestPassword123",
            first_name="Normal",
            last_name="User",
        )

    def test_countries_api(self):
        countries = [{"name": {"common": "India"}, "cca2": "IN"}]

        with patch("integrations.views.get_countries", return_value=countries):
            request = self.factory.get("/api/utils/countries/")
            response = CountriesAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_countries_api_failure(self):
        with patch(
            "integrations.views.get_countries",
            side_effect=Exception("API unavailable"),
        ):
            request = self.factory.get("/api/utils/countries/")
            response = CountriesAPIView.as_view()(request)

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    def test_exchange_rates_api(self):
        exchange_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
            "time_last_update_utc": "2026-12-11",
        }

        with patch(
            "integrations.views.get_exchange_rates",
            return_value=exchange_data,
        ):
            request = self.factory.get("/api/utils/exchange-rates/")
            response = ExchangeRatesAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["conversion_available"])

    def test_exchange_rates_invalid_currency(self):
        request = self.factory.get(
            "/api/utils/exchange-rates/?base_currency=INVALID"
        )
        response = ExchangeRatesAPIView.as_view()(request)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_exchange_rates_salary_conversion(self):
        exchange_data = {
            "result": "success",
            "rates": {"INR": 1, "USD": 0.012},
        }

        with patch(
            "integrations.views.get_exchange_rates",
            return_value=exchange_data,
        ), patch(
            "integrations.views.convert_salary",
            return_value=12.0,
        ):
            request = self.factory.get(
                "/api/utils/exchange-rates/"
                "?base_currency=INR&amount=1000&to_currency=USD"
            )
            response = ExchangeRatesAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["conversion"]["converted_amount"],
            12.0,
        )

    def test_external_job_list_api(self):
        ExternalJob.objects.create(
            source="remotive",
            external_id="201",
            title="Python Developer",
            company_name="Example Company",
            url="https://example.com/jobs/201",
        )

        request = self.factory.get("/api/external-jobs/")
        response = ExternalJobListAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_external_job_search_filter(self):
        ExternalJob.objects.create(
            source="remotive",
            external_id="202",
            title="Python Developer",
            company_name="Example Company",
            url="https://example.com/jobs/202",
        )

        ExternalJob.objects.create(
            source="remotive",
            external_id="203",
            title="Java Developer",
            company_name="Another Company",
            url="https://example.com/jobs/203",
        )

        request = self.factory.get(
            "/api/external-jobs/?search=Python"
        )
        response = ExternalJobListAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_admin_can_import_remotive_jobs(self):
        remote_jobs = {
            "imported": 2,
            "skipped": 0,
            "total_received": 2,
        }

        with patch(
            "integrations.views.import_remotive_jobs",
            return_value=remote_jobs,
        ):
            request = self.factory.post(
                "/api/external-jobs/import/",
                {"limit": 50},
                format="json",
            )
            force_authenticate(request, user=self.admin_user)
            response = ImportRemotiveJobsAPIView.as_view()(request)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["imported"], 2)

    def test_normal_user_cannot_import_remotive_jobs(self):
        request = self.factory.post(
            "/api/external-jobs/import/",
            {"limit": 50},
            format="json",
        )
        force_authenticate(request, user=self.normal_user)
        response = ImportRemotiveJobsAPIView.as_view()(request)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_import_remotive_invalid_limit(self):
        request = self.factory.post(
            "/api/external-jobs/import/",
            {"limit": 500},
            format="json",
        )
        force_authenticate(request, user=self.admin_user)
        response = ImportRemotiveJobsAPIView.as_view()(request)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
