
from datetime import timedelta

import requests

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import CountryCache, ExchangeRateCache, ExternalJob
from jobs.models import Category


REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
COUNTRIES_URL = (
    "https://restcountries.com/v3.1/all"
    "?fields=name,cca2,currencies"
)
EXCHANGE_RATE_URL = "https://open.er-api.com/v6/latest/{}"

CACHE_DURATION = timedelta(hours=12)


def fetch_json(url, params=None):
    """
    Fetch JSON from a public API.
    Raises an exception if the API request fails.
    """
    response = requests.get(
        url,
        params=params,
        timeout=20
    )
    response.raise_for_status()
    return response.json()


def get_countries():
    """
    Return cached countries if the cache is fresh.
    Otherwise fetch and update the cache.
    """

    cache = CountryCache.objects.order_by("-fetched_at").first()

    if cache and timezone.now() - cache.fetched_at < CACHE_DURATION:
        return cache.data

    try:
        countries = fetch_json(COUNTRIES_URL)

        CountryCache.objects.update_or_create(
            pk=cache.pk if cache else 1,
            defaults={"data": countries}
        )

        return countries

    except requests.RequestException:
        if cache:
            return cache.data
        raise


def is_valid_country_code(country_code):
    """
    Check whether a two-letter country code exists
    in the REST Countries response.
    """

    if not country_code:
        return False

    countries = get_countries()

    return any(
        country.get("cca2", "").upper() == country_code.upper()
        for country in countries
    )


def get_exchange_rates(base_currency="INR"):
    """
    Return exchange rates for a base currency.
    Rates are cached for 12 hours.
    """

    base_currency = base_currency.upper()

    cache = ExchangeRateCache.objects.filter(
        base_currency=base_currency
    ).first()

    if cache and timezone.now() - cache.fetched_at < CACHE_DURATION:
        return cache.data

    try:
        data = fetch_json(
            EXCHANGE_RATE_URL.format(base_currency)
        )

        if data.get("result") != "success":
            raise ValueError("Exchange rate API returned an unsuccessful result.")

        ExchangeRateCache.objects.update_or_create(
            base_currency=base_currency,
            defaults={"data": data}
        )

        return data

    except (requests.RequestException, ValueError):
        if cache:
            # Keep conversions available during a provider outage using the last known rates.
            return cache.data
        return None


def convert_salary(amount, from_currency, to_currency):
    """
    Convert salary using the exchange rate API.

    Returns None when conversion is unavailable.
    """

    if amount is None:
        return None

    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    if from_currency == to_currency:
        return amount

    exchange_data = get_exchange_rates(from_currency)

    if not exchange_data:
        return None

    rates = exchange_data.get("rates", {})
    rate = rates.get(to_currency)

    if rate is None:
        return None

    return round(float(amount) * float(rate), 2)


def import_remotive_jobs(category=None, limit=50):
    """
    Import remote jobs from Remotive.

    Duplicate jobs are skipped using source + external_id.
    """

    params = {"limit": limit}

    if category:
        params["category"] = category

    data = fetch_json(REMOTIVE_URL, params=params)
    remote_jobs = data.get("jobs", [])

    imported_count = 0
    skipped_count = 0

    for item in remote_jobs:

        external_id = str(item.get("id", "")).strip()

        if not external_id:
            skipped_count += 1
            continue

        if ExternalJob.objects.filter(
            source="remotive",
            external_id=external_id
        ).exists():
            skipped_count += 1
            continue

        category_name = item.get("category", "")
        category_obj = Category.objects.filter(
            name__iexact=category_name
        ).first() if category_name else None

        published_at = parse_datetime(item.get("publication_date") or "")

        url = item.get("url") or ""
        if not url:
            skipped_count += 1
            continue

        ExternalJob.objects.create(
            source="remotive",
            external_id=external_id,
            title=item.get("title", "Untitled")[:255],
            company_name=item.get("company_name", "Unknown")[:255],
            category=category_obj,
            job_type=item.get("job_type", "")[:50],
            location=item.get("candidate_required_location", "")[:255],
            salary_text=item.get("salary", "")[:255],
            url=item.get("url", ""),
            published_at=published_at,
        )

        imported_count += 1

    return {
        "imported": imported_count,
        "skipped": skipped_count,
        "total_received": len(remote_jobs),
    }
