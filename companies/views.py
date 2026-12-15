from django.db import transaction
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.generics import ListCreateAPIView
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from .models import Company, CompanyMember, CompanyInvite
from .serializers import (
    CompanyCreateSerializer,
    CompanyDetailSerializer,
    CompanyUpdateSerializer,
    CompanyListSerializer,
    CompanyMemberSerializer,
    CompanyInviteSerializer,
    AcceptCompanyInviteSerializer
)
from .permissions import IsCompanyMember, IsCompanyAdmin
from .filters import CompanyFilter
from .pagination import CompanyPagination
from django.shortcuts import get_object_or_404
from accounts.permissions import HasPermission
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone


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


class CompanyVerificationView(APIView):

    permission_classes = [HasPermission("companies.verify")]

    def post(self, request, slug):

        company = get_object_or_404(
            Company,
            slug=slug
        )

        # Only pending companies can be verified
        if company.status != Company.Status.PENDING:
            return Response(
                {
                    "message": "Only pending companies can be verified."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Approve the company
        company.status = Company.Status.VERIFIED
        company.save(update_fields=["status", "updated_at"])

        serializer = CompanyDetailSerializer(company)

        return Response(
            {
                "message": "Company verified successfully.",
                "company": serializer.data
            },
            status=status.HTTP_200_OK
        )

# View Company Team Members
class CompanyMemberListView(APIView):

    permission_classes = [IsCompanyAdmin]

    def get(self, request):

        membership = request.user.company_membership

        members = CompanyMember.objects.filter(
            company=membership.company
        ).select_related("user")

        serializer = CompanyMemberSerializer(
            members,
            many=True
        )

        return Response(
            {
                "message": "Company members retrieved successfully.",
                "members": serializer.data
            },
            status=status.HTTP_200_OK
        )

# Remove Company Member
class CompanyMemberRemoveView(APIView):

    permission_classes = [IsCompanyAdmin]

    def delete(self, request, id):

        membership = request.user.company_membership
        company = membership.company

        # Find the member only within the logged-in admin's company
        member = get_object_or_404(
            CompanyMember,
            id=id,
            company=company
        )

        # Prevent removal of the last Company Admin
        if member.role_in_company == CompanyMember.Role.ADMIN:

            admin_count = CompanyMember.objects.filter(
                company=company,
                role_in_company=CompanyMember.Role.ADMIN
            ).count()

            if admin_count <= 1:
                return Response(
                    {
                        "message": "The last Company Admin cannot be removed."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Remove the member
        member.delete()

        return Response(
            {
                "message": "Company member removed successfully."
            },
            status=status.HTTP_200_OK
        )


# Send Company Invitation
class CompanyInviteListCreateView(APIView):

    permission_classes = [IsCompanyAdmin]

    def get(self, request):
        membership = request.user.company_membership
        company = membership.company

        invitations = CompanyInvite.objects.filter(
            company=company
        )

        serializer = CompanyInviteSerializer(
            invitations,
            many=True
        )

        return Response(
            {
                "message": "Company invitations retrieved successfully.",
                "invitations": serializer.data
            },
            status=status.HTTP_200_OK
        )

    def post(self, request):
        membership = request.user.company_membership
        company = membership.company

        serializer = CompanyInviteSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]

        # Check whether the user is already a member of a company
        if CompanyMember.objects.filter(
            user__email__iexact=email
        ).exists():
            return Response(
                {
                    "message": "This user is already a member of a company."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Prevent duplicate pending invitations
        existing_invitation = CompanyInvite.objects.filter(
            company=company,
            email__iexact=email,
            status=CompanyInvite.Status.PENDING
        ).first()

        if existing_invitation:
            return Response(
                {
                    "message": "A pending invitation already exists for this email."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create invitation
        invitation = serializer.save(company=company)

        # Send invitation email
        subject = f"Invitation to join {company.name}"

        message = (
            f"Hello,\n\n"
            f"You have been invited to join {company.name} "
            f"as a {invitation.get_role_in_company_display()}.\n\n"
            f"Your invitation token is:\n"
            f"{invitation.token}\n\n"
            f"Use this token to accept your invitation through HireHub.\n"
            f"This invitation expires in 7 days.\n"
        )

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [invitation.email],
            fail_silently=False
        )

        return Response(
            {
                "message": "Invitation sent successfully.",
                "invitation": CompanyInviteSerializer(invitation).data
            },
            status=status.HTTP_201_CREATED
        )


# Accept Company Invitation
class CompanyInviteAcceptView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = AcceptCompanyInviteSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        token = serializer.validated_data["token"]

        with transaction.atomic():

            # Find invitation and lock it during acceptance
            invitation = CompanyInvite.objects.select_for_update().filter(
                token=token
            ).first()

            if not invitation:
                return Response(
                    {"message": "Invalid invitation token."},
                    status=status.HTTP_404_NOT_FOUND
                )

            if invitation.company.status != Company.Status.VERIFIED:
                return Response(
                    {
                        "message": (
                            "This company is awaiting platform verification. "
                            "The invitation can be accepted after an administrator verifies it."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Check invitation status
            if invitation.status == CompanyInvite.Status.ACCEPTED:
                return Response(
                    {"message": "This invitation has already been accepted."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if invitation.status == CompanyInvite.Status.EXPIRED:
                return Response(
                    {"message": "This invitation has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check expiry date
            if invitation.expires_at <= timezone.now():

                invitation.status = CompanyInvite.Status.EXPIRED
                invitation.save(update_fields=["status"])

                return Response(
                    {"message": "This invitation has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check whether logged-in user's email matches
            if request.user.email.lower() != invitation.email.lower():
                return Response(
                    {
                        "message": (
                            "Your email address does not match "
                            "the invitation email."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Check whether user already belongs to a company
            if CompanyMember.objects.filter(
                user=request.user
            ).exists():
                return Response(
                    {
                        "message": "You are already a member of a company."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Add user to the invited company
            CompanyMember.objects.create(
                company=invitation.company,
                user=request.user,
                role_in_company=invitation.role_in_company
            )

            # Mark invitation as accepted
            invitation.status = CompanyInvite.Status.ACCEPTED
            invitation.save(update_fields=["status"])

        return Response(
            {
                "message": "Invitation accepted successfully.",
                "company": invitation.company.name,
                "role": invitation.role_in_company
            },
            status=status.HTTP_200_OK
        )

