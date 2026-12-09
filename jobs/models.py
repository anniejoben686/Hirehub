
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Job(models.Model):

    class JobType(models.TextChoices):
        FULL_TIME = "FULL_TIME", "Full Time"
        PART_TIME = "PART_TIME", "Part Time"
        CONTRACT = "CONTRACT", "Contract"
        INTERNSHIP = "INTERNSHIP", "Internship"
        FREELANCE = "FREELANCE", "Freelance"

    class WorkMode(models.TextChoices):
        ONSITE = "ONSITE", "Onsite"
        REMOTE = "REMOTE", "Remote"
        HYBRID = "HYBRID", "Hybrid"

    class ExperienceLevel(models.TextChoices):
        ENTRY = "ENTRY", "Entry Level"
        JUNIOR = "JUNIOR", "Junior"
        MID = "MID", "Mid Level"
        SENIOR = "SENIOR", "Senior"
        LEAD = "LEAD", "Lead"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        CLOSED = "CLOSED", "Closed"

    # Foreign key to the Company model in the companies app
    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.PROTECT,
        related_name="jobs"
    )

    # Foreign key to the existing custom User model
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="posted_jobs"
    )

    title = models.CharField(max_length=255)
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
    country_code = models.CharField(max_length=2, blank=True)

    job_type = models.CharField(
        max_length=20,
        choices=JobType.choices
    )

    work_mode = models.CharField(
        max_length=20,
        choices=WorkMode.choices
    )

    experience_level = models.CharField(
        max_length=20,
        choices=ExperienceLevel.choices
    )

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )

    salary_currency = models.CharField(
        max_length=3,
        default="INR"
    )

    openings = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    deadline = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    views_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(openings__gte=1),
                name="job_openings_at_least_one"
            ),
            models.CheckConstraint(
                condition=(
                    Q(salary_min__isnull=True)
                    | Q(salary_max__isnull=True)
                    | Q(salary_max__gte=models.F("salary_min"))
                ),
                name="job_salary_max_gte_min"
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValidationError({
                "salary_max": "Maximum salary cannot be less than minimum salary."
            })

        if self.deadline and self.deadline < timezone.localdate():
            raise ValidationError({
                "deadline": "Job deadline cannot be in the past."
            })

        if self.openings is not None and self.openings < 1:
            raise ValidationError({
                "openings": "At least one opening is required."
            })

    def __str__(self):
        return self.title
