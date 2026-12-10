
import django_filters
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta

from .models import Job


class JobFilter(django_filters.FilterSet):

    category = django_filters.NumberFilter(
        field_name="category__id"
    )

    skill = django_filters.NumberFilter(
        field_name="skills__id"
    )

    skills = django_filters.CharFilter(
        method="filter_multiple_skills"
    )

    job_type = django_filters.CharFilter(
        field_name="job_type",
        lookup_expr="iexact"
    )

    work_mode = django_filters.CharFilter(
        field_name="work_mode",
        lookup_expr="iexact"
    )

    experience_level = django_filters.CharFilter(
        field_name="experience_level",
        lookup_expr="iexact"
    )

    location = django_filters.CharFilter(
        field_name="location",
        lookup_expr="icontains"
    )

    country_code = django_filters.CharFilter(
        field_name="country_code",
        lookup_expr="iexact"
    )

    salary_min = django_filters.NumberFilter(
        method="filter_salary_min"
    )

    salary_max = django_filters.NumberFilter(
        method="filter_salary_max"
    )

    company = django_filters.NumberFilter(
        field_name="company__id"
    )

    posted_within = django_filters.NumberFilter(
        method="filter_posted_within"
    )

    def filter_multiple_skills(self, queryset, name, value):
        try:
            skill_ids = [
                int(skill_id.strip())
                for skill_id in value.split(",")
                if skill_id.strip()
            ]
        except ValueError:
            return queryset.none()

        if not skill_ids:
            return queryset

        return queryset.filter(
            skills__id__in=skill_ids
        ).distinct()

    def filter_salary_min(self, queryset, name, value):
        return queryset.filter(
            Q(salary_max__gte=value) |
            Q(salary_max__isnull=True)
        )

    def filter_salary_max(self, queryset, name, value):
        return queryset.filter(
            Q(salary_min__lte=value) |
            Q(salary_min__isnull=True)
        )

    def filter_posted_within(self, queryset, name, value):
        if value <= 0:
            return queryset.none()

        start_date = timezone.now() - timedelta(days=value)

        return queryset.filter(
            created_at__gte=start_date
        )

    class Meta:
        model = Job
        fields = [
            "category",
            "skill",
            "skills",
            "job_type",
            "work_mode",
            "experience_level",
            "location",
            "country_code",
            "salary_min",
            "salary_max",
            "company",
            "posted_within",
        ]
