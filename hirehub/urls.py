
from django.contrib import admin
from django.urls import path, include
from companies.views import CompanyInviteAcceptView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Accounts
    path("api/auth/", include("accounts.urls")),

    # Companies
    path("api/companies/", include("companies.urls")),

    # Jobs - Developer 3
    path("api/jobs/", include("jobs.urls")),
    path("api/admin/", include("jobs.admin_urls")),

    # Applications
    path("api/applications/", include("applications.urls")),

    # Interviews and Offers
    path("api/interviews/", include("interviews.urls")),
    path("api/offers/", include("interviews.offers_urls")),

    # Messaging
    path("api/", include("messaging.urls")),

    # Notifications
    path("api/notifications/", include("notifications.urls")),

    # Moderation
    path("api/", include("moderation.urls")),

    # External integrations - Developer 3
    path("api/", include("integrations.urls")),
    path("api/integrations/", include("integrations.urls")),

    # Company invitation acceptance
    path(
        "api/invites/accept/",
        CompanyInviteAcceptView.as_view(),
        name="accept-invitation",
    ),
]
