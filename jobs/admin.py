
from django.contrib import admin
from .models import Category, Skill, Job


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "company",
        "posted_by",
        "job_type",
        "work_mode",
        "status",
        "deadline",
        "created_at",
    )

    list_filter = (
        "status",
        "job_type",
        "work_mode",
        "experience_level",
        "category",
    )

    search_fields = (
        "title",
        "description",
        "location",
        "company__name",
    )

    filter_horizontal = ("skills",)
