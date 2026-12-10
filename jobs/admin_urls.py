from django.urls import path

from .views import (
    CategoryDetailView,
    CategoryListCreateView,
    SkillDetailView,
    SkillListCreateView,
)

urlpatterns = [
    path("categories/", CategoryListCreateView.as_view(), name="admin-category-list"),
    path("categories/<int:pk>/", CategoryDetailView.as_view(), name="admin-category-detail"),
    path("skills/", SkillListCreateView.as_view(), name="admin-skill-list"),
    path("skills/<int:pk>/", SkillDetailView.as_view(), name="admin-skill-detail"),
]
