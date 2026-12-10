from django.contrib import admin
from .models import Company, CompanyMember


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):

    list_display = [
        'id',
        'name',
        'industry',
        'city',
        'status',
        'created_at'
    ]

    list_filter = [
        'status',
        'industry',
        'country_code'
    ]

    search_fields = [
        'name',
        'city',
        'industry'
    ]

    readonly_fields = [
        'created_at',
        'updated_at'
    ]


@admin.register(CompanyMember)
class CompanyMemberAdmin(admin.ModelAdmin):

    list_display = [
        'id',
        'company',
        'user',
        'role_in_company',
        'joined_at'
    ]

    list_filter = [
        'role_in_company'
    ]

    search_fields = [
        'company__name',
        'user__email'
    ]

    readonly_fields = [
        'joined_at'
    ]