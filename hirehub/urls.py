
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),

    # Accounts
    path("api/accounts/", include("accounts.urls")),

    # Companies
    path("api/companies/", include("companies.urls")),

    # Jobs - Developer 3
    path("api/jobs/", include("jobs.urls")),

    # Other modules
    path("api/applications/", include("applications.urls")),
    path("api/interviews/", include("interviews.urls")),
    path("api/messaging/", include("messaging.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/moderation/", include("moderation.urls")),

    # External integrations - Developer 3
    path("api/", include("integrations.urls")),
]
