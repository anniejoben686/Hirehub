
from django.conf import settings
from django.db import models


class Report(models.Model):

    class TargetType(models.TextChoices):
        JOB = "JOB", "Job"
        COMPANY = "COMPANY", "Company"

    class Reason(models.TextChoices):
        FAKE_JOB = "FAKE_JOB", "Fake Job"
        FRAUD = "FRAUD", "Fraud"
        MISLEADING = "MISLEADING", "Misleading Information"
        INAPPROPRIATE = "INAPPROPRIATE", "Inappropriate Content"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reports"
    )

    target_type = models.CharField(
        max_length=20,
        choices=TargetType.choices
    )

    target_id = models.PositiveIntegerField()

    reason = models.CharField(
        max_length=30,
        choices=Reason.choices
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="moderation_resolved_reports"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Report #{self.pk} - {self.target_type} - {self.status}"
