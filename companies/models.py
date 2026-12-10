from django.db import models
from django.conf import settings


class Company(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        SUSPENDED = "SUSPENDED", "Suspended"

    name = models.CharField(max_length=255)

    slug = models.SlugField(
        max_length=255,
        unique=True
    )

    description = models.TextField(blank=True)

    website = models.URLField(blank=True)

    country_code = models.CharField(max_length=2)

    city = models.CharField(max_length=100)

    industry = models.CharField(max_length=100)

    size = models.CharField(max_length=50)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_companies"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class CompanyMember(models.Model):

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Company Admin"
        RECRUITER = "RECRUITER", "Recruiter"
        INTERVIEWER = "INTERVIEWER", "Interviewer"

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="members"
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_membership"
    )

    role_in_company = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.RECRUITER
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-joined_at"]

    def __str__(self):
        return f"{self.user} - {self.company} ({self.role_in_company})"
