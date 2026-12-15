from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from accounts.models import User, Role, Permission, CandidateProfile, Education


class CandidateRegistrationSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )
    is_candidate = serializers.BooleanField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "password",
            "first_name",
            "last_name",
            "phone",
            "is_candidate",
        ]

    def to_internal_value(self, data):
        """Reject attempts to choose a role through public registration."""
        if hasattr(data, "keys"):
            injected_fields = {"role", "role_id", "roleId"}.intersection(
                data.keys()
            )
            if injected_fields:
                raise serializers.ValidationError({
                    field: "Roles cannot be assigned during public registration."
                    for field in sorted(injected_fields)
                })

        return super().to_internal_value(data)

    @transaction.atomic
    def create(self, validated_data):

        password = validated_data.pop("password")
        is_candidate = validated_data.pop("is_candidate")
        role = (
            Role.objects.get(name="CANDIDATE")
            if is_candidate
            else None
        )

        user = User.objects.create_user(
            password=password,
            role=role,
            **validated_data
        )

        if is_candidate:
            CandidateProfile.objects.create(user=user)

        return user

    
class CandidateProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = CandidateProfile
        fields = [
            "id",
            "headline",
            "bio",
            "experience_years",
            "current_location",
            "expected_salary",
            "currency",
            "resume",
            "linkedin_url",
            "is_open_to_work",
        ]

        read_only_fields = ["id", "resume"]
        

class EducationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Education
        fields = [
            "id",
            "institution",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "grade",
        ]

        read_only_fields = ["id"]

    def validate(self, attrs):
        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )
        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None)
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({
                "end_date": "End date cannot be earlier than start date."
            })

        return attrs
        

class EmailLoginSerializer(TokenObtainPairSerializer):

    username_field = User.USERNAME_FIELD

class LogoutSerializer(serializers.Serializer):

    refresh = serializers.CharField()

    def validate(self, attrs):

        refresh_token = attrs.get("refresh")

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()

        except TokenError:
            raise serializers.ValidationError(
                {"refresh": "Invalid or expired refresh token."}
            )

        return attrs

class PermissionSerializer(serializers.ModelSerializer):

    class Meta:
        model = Permission
        fields = [
            "id",
            "codename",
            "name",
            "module",
        ]


class RoleSerializer(serializers.ModelSerializer):

    permissions = PermissionSerializer(many=True, read_only=True)

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "description",
            "permissions",
            "is_system",
        ]


class AdminUserListSerializer(serializers.ModelSerializer):

    role = serializers.CharField(
        source="role.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "date_joined",
        ]
