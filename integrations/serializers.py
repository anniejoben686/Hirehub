
from rest_framework import serializers

from .models import ExternalJob


class ExternalJobSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = ExternalJob
        fields = [
            "id",
            "source",
            "external_id",
            "title",
            "company_name",
            "category",
            "category_name",
            "job_type",
            "location",
            "salary_text",
            "url",
            "published_at",
            "imported_at",
        ]

        read_only_fields = fields
