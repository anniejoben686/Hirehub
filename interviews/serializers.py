
from rest_framework import serializers

from .models import Interview, InterviewFeedback, Offer


class InterviewSerializer(serializers.ModelSerializer):

    interviewer_name = serializers.CharField(
        source="interviewer.get_full_name",
        read_only=True
    )

    class Meta:
        model = Interview
        fields = "__all__"
        read_only_fields = ["id"]


class InterviewFeedbackSerializer(serializers.ModelSerializer):

    class Meta:
        model = InterviewFeedback
        fields = "__all__"
        read_only_fields = ["id", "submitted_at", "interview"]


class OfferSerializer(serializers.ModelSerializer):

    class Meta:
        model = Offer
        fields = "__all__"
        read_only_fields = ["id", "status"]
