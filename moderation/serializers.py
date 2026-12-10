
from rest_framework import serializers

from jobs.models import Job
from companies.models import Company

from .models import Report


class ReportSerializer(serializers.ModelSerializer):

    class Meta:
        model = Report
        fields = [
            "id",
            "reporter",
            "target_type",
            "target_id",
            "reason",
            "status",
            "resolved_by",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "reporter",
            "status",
            "resolved_by",
            "created_at",
        ]

    def validate(self, attrs):
        target_type = attrs.get("target_type")
        target_id = attrs.get("target_id")

        if target_type == Report.TargetType.JOB:
            if not Job.objects.filter(id=target_id).exists():
                raise serializers.ValidationError({
                    "target_id": "The specified job does not exist."
                })

        elif target_type == Report.TargetType.COMPANY:
            if not Company.objects.filter(id=target_id).exists():
                raise serializers.ValidationError({
                    "target_id": "The specified company does not exist."
                })

        return attrs
