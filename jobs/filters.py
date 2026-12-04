
import django_filters

from .models import Job


class JobFilter(django_filters.FilterSet):

    category = django_filters.NumberFilter(
        field_name="category__id"
    )

    skill = django_filters.NumberFilter(
        field_name="skills__id"
    )

    job_type = django_filters.CharFilter(
        field_name="job_type"
    )

    work_mode = django_filters.CharFilter(
        field_name="work_mode"
    )

    experience_level = django_filters.CharFilter(
        field_name="experience_level"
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
        field_name="salary_min",
        lookup_expr="gte"
    )

    salary_max = django_filters.NumberFilter(
        field_name="salary_max",
        lookup_expr="lte"
    )

    class Meta:
        model = Job
        fields = [
            "category",
            "skill",
            "job_type",
            "work_mode",
            "experience_level",
            "location",
            "country_code",
            "salary_min",
            "salary_max",
        ]
