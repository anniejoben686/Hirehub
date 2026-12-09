
import django_filters
from .models import Company


class CompanyFilter(django_filters.FilterSet):

    class Meta:
        model = Company

        fields = {
            'country_code': ['exact'],
            'size': ['exact'],
            'status': ['exact'],
        }
