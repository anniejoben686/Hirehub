
from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path("admin/", admin.site.urls),

    # Authentication
    path("api/auth/", include("accounts.urls")),

    # Companies
    path("api/companies/", include("companies.urls")),

    # Jobs
    path("api/jobs/", include("jobs.urls")),

    # Job-related application endpoints
    path("api/jobs/", include("applications.job_urls")),

    # Applications
    path("api/applications/", include("applications.urls")),

    # Interviews and Offers
    path("api/interviews/", include("interviews.urls")),

    # Messaging
    path("api/messaging/", include("messaging.urls")),

    # Notifications
    path("api/notifications/", include("notifications.urls")),

    # Moderation
    path("api/moderation/", include("moderation.urls")),

    # Integrations
    path("api/integrations/", include("integrations.urls")),
]
