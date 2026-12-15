
from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "reporter",
        "target_type",
        "target_id",
        "reason",
        "status",
        "resolved_by",
        "created_at",
    )

    list_filter = (
        "target_type",
        "reason",
        "status",
        "created_at",
    )

    search_fields = (
        "reporter__username",
        "reporter__email",
        "target_id",
    )

    readonly_fields = (
        "reporter",
        "created_at",
    )

    ordering = ("-created_at",)
