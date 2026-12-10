from django.db import transaction
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.generics import ListCreateAPIView
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from .models import Company, CompanyMember
from .serializers import (
    CompanyCreateSerializer,
    CompanyDetailSerializer,
    CompanyUpdateSerializer,
    CompanyListSerializer
)
from .permissions import IsCompanyMember, IsCompanyAdmin
from .filters import CompanyFilter
from .pagination import CompanyPagination



class CompanyRegistrationView(ListCreateAPIView):

    queryset = Company.objects.all()

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_class = CompanyFilter

    search_fields = ['name', 'industry']

    ordering_fields = ['name', 'created_at']

    pagination_class = CompanyPagination

    def get_permissions(self):

        if self.request.method == "POST":
            return [IsAuthenticated()]

        return [AllowAny()]

    def get_serializer_class(self):

        if self.request.method == "POST":
            return CompanyCreateSerializer

        return CompanyListSerializer

    def get(self, request, *args, **kwargs):

        return self.list(request, *args, **kwargs)

    def post(self, request):

        serializer = CompanyCreateSerializer(data=request.data)

        if serializer.is_valid():

            with transaction.atomic():

                company = serializer.save(
                    created_by=request.user
                )

                CompanyMember.objects.create(
                    company=company,
                    user=request.user,
                    role_in_company=CompanyMember.Role.ADMIN
                )

            response_serializer = CompanyDetailSerializer(company)

            return Response(
                {
                    "message": "Company registered successfully.",
                    "company": response_serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class CompanyProfileView(APIView):

    def get_permissions(self):

        if self.request.method == "PATCH":
            return [IsCompanyAdmin()]

        return [IsCompanyMember()]

    def get(self, request):

        membership = request.user.company_membership
        company = membership.company

        serializer = CompanyDetailSerializer(company)

        return Response(
            {
                "message": "Company profile retrieved successfully.",
                "company": serializer.data
            },
            status=status.HTTP_200_OK
        )

    def patch(self, request):

        membership = request.user.company_membership
        company = membership.company

        serializer = CompanyUpdateSerializer(
            company,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            response_serializer = CompanyDetailSerializer(company)

            return Response(
                {
                    "message": "Company profile updated successfully.",
                    "company": response_serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
