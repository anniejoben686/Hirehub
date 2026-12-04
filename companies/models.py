
from django.db import models
from django.conf import settings
import uuid


class Company(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Verified", "Verified"),
        ("Rejected", "Rejected"),
        ("Suspended", "Suspended"),
    ]

    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    country_code = models.CharField(max_length=5)
    city = models.CharField(max_length=100)
    size = models.CharField(max_length=50, blank=True)
    industry = models.CharField(max_length=100, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_companies"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CompanyMember(models.Model):

    ROLE_CHOICES = [
        ("COMPANY_ADMIN", "Company Admin"),
        ("RECRUITER", "Recruiter"),
        ("INTERVIEWER", "Interviewer"),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="members"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_memberships"
    )

    role_in_company = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES
    )

    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "user"],
                name="unique_company_member"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.company}"


class CompanyInvite(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Expired", "Expired"),
        ("Cancelled", "Cancelled"),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="invites"
    )

    email = models.EmailField()

    role_in_company = models.CharField(
        max_length=30,
        choices=CompanyMember.ROLE_CHOICES
    )

    token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    expires_at = models.DateTimeField()

    def __str__(self):
        return f"{self.email} - {self.company}"
