
from rest_framework import serializers
from .models import Application, ApplicationStatusHistory


class ApplicationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Application
        fields = [
            "id",
            "job",
            "candidate",
            "resume",
            "cover_letter",
            "status",
            "applied_at",
        ]
        read_only_fields = [
            "id",
            "candidate",
            "status",
            "applied_at",
        ]


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ApplicationStatusHistory
        fields = [
            "id",
            "application",
            "old_status",
            "new_status",
            "changed_by",
            "note",
            "changed_at",
        ]
        read_only_fields = [
            "id",
            "old_status",
            "new_status",
            "changed_by",
            "changed_at",
        ]
