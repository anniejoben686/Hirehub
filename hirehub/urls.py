
from django.contrib import admin
from django.urls import path, include
from companies.views import CompanyInviteAcceptView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Accounts
   
    # Auth alias used by the current account routes
    path("api/auth/", include("accounts.urls")),

    # Companies
    path("api/companies/", include("companies.urls")),

    # Jobs - Developer 3
    path("api/jobs/", include("jobs.urls")),
    path("api/admin/", include("jobs.admin_urls")),

    # Other modules
    path("api/applications/", include("applications.urls")),
    path("api/interviews/", include("interviews.urls")),
    path("api/messaging/", include("messaging.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/moderation/", include("moderation.urls")),
    # External integrations - Developer 3
    path("api/", include("integrations.urls")),
    # Namespaced alias for integrations clients
    path("api/integrations/", include("integrations.urls")),

    path("api/invites/accept/",CompanyInviteAcceptView.as_view(),name="accept-invitation"),
]
