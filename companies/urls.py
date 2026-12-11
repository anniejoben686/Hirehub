
from django.urls import path
from .views import (
    CompanyRegistrationView,
    CompanyProfileView,
    CompanyVerificationView,
    CompanyMemberListView,
    CompanyMemberRemoveView,
    CompanyInviteListCreateView
)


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

    path(
        '<slug:slug>/verify/',
        CompanyVerificationView.as_view(),
        name='company-verify'
    ),

    path(
        'me/members/',
        CompanyMemberListView.as_view(),
        name='company-members'
    ),

    path(
        'me/members/<int:id>/',
        CompanyMemberRemoveView.as_view(),
        name='company-member-remove'
    ),

    path(
        'me/invites/',
        CompanyInviteListCreateView.as_view(),
        name='company-invites'
    ),

    
]
