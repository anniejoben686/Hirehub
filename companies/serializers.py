from rest_framework import serializers
from django.utils.text import slugify
from .models import Company, CompanyMember, CompanyInvite


# Company Registration Serializer
class CompanyCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Company

        fields = [
            'id',
            'name',
            'slug',
            'description',
            'website',
            'country_code',
            'city',
            'industry',
            'size',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'slug',
            'created_at'
        ]

    
    def validate_country_code(self, value):
        value = value.upper()

        if len(value) != 2 or not value.isalpha():
            raise serializers.ValidationError(
                "Enter a valid two-letter country code."
            )

        return value

    def create(self, validated_data):

        # Generate slug from company name
        base_slug = slugify(validated_data['name'])

        slug = base_slug
        counter = 1

        # Ensure slug is unique
        while Company.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        # Create company
        company = Company.objects.create(
            slug=slug,
            **validated_data
        )

        return company


# Company Detail Serializer
class CompanyDetailSerializer(serializers.ModelSerializer):

    class Meta:
        model = Company

        fields = '__all__'

        read_only_fields = [
            'id',
            'name',
            'slug',
            'description',
            'website',
            'country_code',
            'city',
            'industry',
            'size',
            'status',
            'created_by',
            'created_at',
            'updated_at'
        ]


# Company Update Serializer
class CompanyUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Company

        fields = [
            'name',
            'description',
            'website',
            'country_code',
            'city',
            'industry',
            'size'
        ]


# Company List Serializer
class CompanyListSerializer(serializers.ModelSerializer):

    class Meta:
        model = Company

        fields = [
            'id',
            'name',
            'slug',
            'description',
            'website',
            'country_code',
            'city',
            'industry',
            'size',
            'status',
            'created_at'
        ]

# Company Member Serializer
class CompanyMemberSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    first_name = serializers.CharField(
        source="user.first_name",
        read_only=True
    )

    last_name = serializers.CharField(
        source="user.last_name",
        read_only=True
    )

    class Meta:
        model = CompanyMember

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "role_in_company",
            "joined_at"
        ]

class CompanyInviteSerializer(serializers.ModelSerializer):

    class Meta:
        model = CompanyInvite
        fields = [
            "id",
            "email",
            "role_in_company",
            "status",
            "expires_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "expires_at",
            "created_at",
        ]


# Accept Company Invitation Serializer
class AcceptCompanyInviteSerializer(serializers.Serializer):

    token = serializers.UUIDField()

