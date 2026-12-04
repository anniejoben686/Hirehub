"""
URL configuration for hirehub project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include 

from applications.views import (
    JobApplicationsListView,
    BulkUpdateApplicationStatusView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    
    path(
        "api/jobs/<int:job_id>/applications/",
        JobApplicationsListView.as_view(),
        name="job-applications"
    ),
    path(
        "api/jobs/<int:job_id>/applications/bulk-status/",
        BulkUpdateApplicationStatusView.as_view(),
        name="bulk-update-application-status"
    ),
    path("api/accounts/", include("accounts.urls")),
    path("api/companies/", include("companies.urls")),
    path("api/jobs/", include("jobs.urls")),
    path("api/applications/", include("applications.urls")),
    path("api/interviews/", include("interviews.urls")),
    path("api/messaging/", include("messaging.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/moderation/", include("moderation.urls")),
    path("api/integrations/", include("integrations.urls")),
]

