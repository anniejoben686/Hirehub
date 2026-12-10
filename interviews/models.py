
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Interview(models.Model):

    MODE_CHOICES = [
        ("Online", "Online"),
        ("On-site", "On-site"),
        ("Phone", "Phone"),
    ]

    STATUS_CHOICES = [
        ("Scheduled", "Scheduled"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]

    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.CASCADE,
        related_name="interviews"
    )

    round_number = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    interviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_interviews"
    )

    scheduled_at = models.DateTimeField()

    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    mode = models.CharField(
        max_length=20,
        choices=MODE_CHOICES
    )

    meeting_link = models.URLField(
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Scheduled"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["application", "round_number"],
                name="unique_application_interview_round"
            )
        ]

    def __str__(self):
        return (
            f"{self.application} - "
            f"Round {self.round_number}"
        )


class InterviewFeedback(models.Model):

    RECOMMENDATION_CHOICES = [
        ("Strong Hire", "Strong Hire"),
        ("Hire", "Hire"),
        ("Hold", "Hold"),
        ("Reject", "Reject"),
    ]

    interview = models.OneToOneField(
        Interview,
        on_delete=models.CASCADE,
        related_name="feedback"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ]
    )

    strengths = models.TextField(blank=True)

    weaknesses = models.TextField(blank=True)

    recommendation = models.CharField(
        max_length=20,
        choices=RECOMMENDATION_CHOICES
    )

    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback - {self.interview}"


class Offer(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Declined", "Declined"),
        ("Expired", "Expired"),
    ]

    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.CASCADE,
        related_name="offers"
    )

    salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    joining_date = models.DateField()

    offer_letter = models.FileField(
        upload_to="offers/",
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    expires_at = models.DateTimeField()

    def __str__(self):
        return f"Offer - {self.application}"
