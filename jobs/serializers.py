
from django.utils import timezone
from rest_framework import serializers

from .models import Job, Category, Skill
from integrations.services import is_valid_country_code


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name"]


class JobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="company.name",
        read_only=True
    )

    posted_by_name = serializers.SerializerMethodField()

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    skill_details = SkillSerializer(
        source="skills",
        many=True,
        read_only=True
    )

    class Meta:
        model = Job
        fields = [
            "id",
            "company",
            "company_name",
            "posted_by",
            "posted_by_name",
            "title",
            "description",
            "category",
            "category_name",
            "skills",
            "skill_details",
            "location",
            "country_code",
            "job_type",
            "work_mode",
            "experience_level",
            "salary_min",
            "salary_max",
            "salary_currency",
            "openings",
            "deadline",
            "status",
            "views_count",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "posted_by",
            "status",
            "views_count",
            "created_at",
            "updated_at",
        ]

    def get_posted_by_name(self, obj):
        user = obj.posted_by
        return f"{user.first_name} {user.last_name}".strip() or user.email

    def validate(self, attrs):
        salary_min = attrs.get(
            "salary_min",
            getattr(self.instance, "salary_min", None)
        )

        salary_max = attrs.get(
            "salary_max",
            getattr(self.instance, "salary_max", None)
        )

        if (
            salary_min is not None
            and salary_max is not None
            and salary_max < salary_min
        ):
            raise serializers.ValidationError({
                "salary_max": "Maximum salary cannot be less than minimum salary."
            })

        deadline = attrs.get(
            "deadline",
            getattr(self.instance, "deadline", None)
        )

        if deadline and deadline < timezone.localdate():
            raise serializers.ValidationError({
                "deadline": "Job deadline cannot be in the past."
            })

        openings = attrs.get(
            "openings",
            getattr(self.instance, "openings", 1)
        )

        if openings is None or openings < 1:
            raise serializers.ValidationError({
                "openings": "At least one opening is required."
            })

        currency = attrs.get(
            "salary_currency",
            getattr(self.instance, "salary_currency", "INR")
        )

        if currency and (
            len(currency) != 3 or not currency.isalpha()
        ):
            raise serializers.ValidationError({
                "salary_currency": "Enter a valid three-letter currency code, such as INR or USD."
            })

        country_code = attrs.get(
            "country_code",
            getattr(self.instance, "country_code", "")
        )

        if country_code:
            country_code = country_code.upper()

            try:
                if not is_valid_country_code(country_code):
                    raise serializers.ValidationError({
                        "country_code": "Enter a valid country code, such as IN or US."
                    })
            except serializers.ValidationError:
                raise
            except Exception:
                raise serializers.ValidationError({
                    "country_code": "Country validation is temporarily unavailable. Please try again."
                })

            attrs["country_code"] = country_code

        return attrs


class JobListSerializer(JobSerializer):
    class Meta(JobSerializer.Meta):
        fields = [
            "id",
            "company",
            "company_name",
            "title",
            "description",
            "category",
            "category_name",
            "skill_details",
            "location",
            "country_code",
            "job_type",
            "work_mode",
            "experience_level",
            "salary_min",
            "salary_max",
            "salary_currency",
            "openings",
            "deadline",
            "status",
            "views_count",
            "created_at",
            "updated_at",
        ]
