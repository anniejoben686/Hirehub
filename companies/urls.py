
from django.urls import path
from .views import CompanyRegistrationView, CompanyProfileView

urlpatterns = [
    path(
        '',
        CompanyRegistrationView.as_view(),
        name='company-register'
    ),

    path(
        'me/',
        CompanyProfileView.as_view(),
        name='company-profile'
    ),
]
