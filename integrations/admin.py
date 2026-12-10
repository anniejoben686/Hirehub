
from django.contrib import admin
from .models import ExternalJob, CountryCache, ExchangeRateCache


@admin.register(ExternalJob)
class ExternalJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "company_name",
        "source",
        "job_type",
        "location",
        "published_at",
        "imported_at",
    )

    list_filter = ("source", "job_type")
    search_fields = ("title", "company_name", "location")


@admin.register(CountryCache)
class CountryCacheAdmin(admin.ModelAdmin):
    list_display = ("id", "fetched_at")


@admin.register(ExchangeRateCache)
class ExchangeRateCacheAdmin(admin.ModelAdmin):
    list_display = ("id", "base_currency", "fetched_at")
    search_fields = ("base_currency",)
