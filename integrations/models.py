
from django.db import models


class ExternalJob(models.Model):
    source = models.CharField(max_length=100)
    external_id = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)

    category = models.ForeignKey(
        "jobs.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="external_jobs"
    )

    job_type = models.CharField(max_length=50, blank=True)
    location = models.CharField(max_length=255, blank=True)
    salary_text = models.CharField(max_length=255, blank=True)
    url = models.URLField(max_length=1000)
    published_at = models.DateTimeField(null=True, blank=True)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-imported_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_id"],
                name="unique_external_job_source_id"
            )
        ]

    def __str__(self):
        return f"{self.title} - {self.company_name}"


class CountryCache(models.Model):
    data = models.JSONField(default=list)
    fetched_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Country cache: {self.fetched_at}"


class ExchangeRateCache(models.Model):
    base_currency = models.CharField(max_length=3, unique=True)
    data = models.JSONField(default=dict)
    fetched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["base_currency"]

    def __str__(self):
        return f"Exchange rates for {self.base_currency}"
