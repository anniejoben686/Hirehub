
from django.db import models
from django.conf import settings


class Category(models.Model):

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Skill(models.Model):

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Job(models.Model):

    JOB_TYPE_CHOICES = [
        ("Full-time", "Full-time"),
        ("Part-time", "Part-time"),
        ("Contract", "Contract"),
        ("Internship", "Internship"),
    ]

    WORK_MODE_CHOICES = [
        ("On-site", "On-site"),
        ("Remote", "Remote"),
        ("Hybrid", "Hybrid"),
    ]

    STATUS_CHOICES = [
        ("Draft", "Draft"),
        ("Published", "Published"),
        ("Closed", "Closed"),
    ]

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="jobs"
    )

    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posted_jobs"
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs"
    )

    skills = models.ManyToManyField(
        Skill,
        blank=True,
        related_name="jobs"
    )

    location = models.CharField(max_length=255)

    country_code = models.CharField(max_length=5)

    job_type = models.CharField(
        max_length=20,
        choices=JOB_TYPE_CHOICES
    )

    work_mode = models.CharField(
        max_length=20,
        choices=WORK_MODE_CHOICES
    )

    experience_level = models.CharField(max_length=50)

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    salary_currency = models.CharField(
        max_length=3,
        default="INR"
    )

    openings = models.PositiveIntegerField(default=1)

    deadline = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Draft"
    )

    views_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class ExternalJob(models.Model):

    source = models.CharField(max_length=100)

    external_id = models.CharField(max_length=255)

    title = models.CharField(max_length=255)

    company_name = models.CharField(max_length=255)

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="external_jobs"
    )

    job_type = models.CharField(max_length=50)

    location = models.CharField(max_length=255)

    salary_text = models.CharField(
        max_length=255,
        blank=True
    )

    url = models.URLField()

    published_at = models.DateTimeField(
        null=True,
        blank=True
    )

    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_id"],
                name="unique_external_job_source_id"
            )
        ]

    def __str__(self):
        return self.title
