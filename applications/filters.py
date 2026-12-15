
import django_filters

from .models import Application


class ApplicationFilter(django_filters.FilterSet):

    applied_after = django_filters.DateFilter(
        field_name="applied_at",
        lookup_expr="date__gte"
    )

    applied_before = django_filters.DateFilter(
        field_name="applied_at",
        lookup_expr="date__lte"
    )

    min_experience = django_filters.NumberFilter(
        field_name="candidate__candidate_profile__experience_years",
        lookup_expr="gte"
    )

    class Meta:
        model = Application
        fields = {
            "status": ["exact"],
            "job": ["exact"],
        }
