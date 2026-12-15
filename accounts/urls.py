from django.urls import path
from . import views

urlpatterns = [

    #register candidate
    path(
        "register/",
        views.CandidateRegistrationView.as_view(),
        name="candidate-register"
    ),

    #list all roles and their permissions
    path(
        "admin/roles/",
        views.AdminRoleListView.as_view(),
        name="admin-role-list"
    ),

    path(
        "admin/permissions/",
        views.AdminPermissionListView.as_view(),
        name="admin-permission-list"
    ),

    path(
        "admin/roles/create/",
        views.AdminRoleCreateView.as_view(),
        name="admin-role-create"
    ),

    path(
        "admin/roles/<int:pk>/",
        views.AdminRoleDetailView.as_view(),
        name="admin-role-detail"
    ),

    path(
        "admin/roles/<int:pk>/permissions/",
        views.AdminRolePermissionView.as_view(),
        name="admin-role-permissions"
    ),

    path(
        "admin/users/",
        views.AdminUserListView.as_view(),
        name="admin-user-list"
    ),

    path(
        "admin/users/<int:user_id>/role/",
        views.AdminUserRoleAssignmentView.as_view(),
        name="admin-user-role-assignment"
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

    path(
        "candidate/education/",
        views.CandidateEducationListCreateView.as_view(),
        name="candidate-education-list-create"
    ),

    path(
        "candidate/education/<int:pk>/",
        views.CandidateEducationDetailView.as_view(),
        name="candidate-education-detail"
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
