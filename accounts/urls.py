from django.urls import path
from . import views

urlpatterns = [

    #register candidate
    path(
        "register/",
        views.CandidateRegistrationView.as_view(),
        name="candidate-register"
    ),

    #login with email
    path(
        "login/",
        views.EmailLoginView.as_view(),
        name="email-login"
    ),

    path(
        "candidate/profile/",
        views.CandidateProfileView.as_view(),
        name="candidate-profile"
    ),

    #refresh token
    path(
        "refresh/",
        views.TokenRefreshView.as_view(),
        name="token-refresh"
    ),

    #logout
    path(
        "logout/",
        views.LogoutView.as_view(),
        name="logout"
    ),

    
]