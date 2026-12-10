from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError
from django.shortcuts import get_object_or_404

from accounts.serializers import (
    CandidateRegistrationSerializer,
    EmailLoginSerializer,
    LogoutSerializer,
    CandidateProfileSerializer
)
from accounts.models import CandidateProfile
from accounts.permissions import HasPermission


class CandidateRegistrationView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = CandidateRegistrationSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()

            return Response(
                {
                    "message": "User registered successfully",
                    "user": {
                        "id": user.id,
                        "email": user.email,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "role": user.role.name if user.role else None
                    }
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

class CandidateProfileView(APIView):

    def get_permissions(self):
        if self.request.method == "GET":
            return [HasPermission("profile.view")()]

        if self.request.method == "PUT":
            return [HasPermission("profile.update")()]

        return super().get_permissions()

    def get(self, request):

        profile = get_object_or_404(CandidateProfile,user=request.user)

        serializer = CandidateProfileSerializer(profile)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def put(self, request):

        profile = get_object_or_404(CandidateProfile,user=request.user)

        serializer = CandidateProfileSerializer(
            profile,
            data=request.data
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "message": "Candidate profile updated successfully",
                    "profile": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class EmailLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmailLoginSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK
        )

class LogoutView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LogoutSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        return Response(
            {"message": "Logged out successfully"},
            status=status.HTTP_200_OK
        )

class TokenRefreshView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = TokenRefreshSerializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)

        except TokenError:
            return Response(
                {"refresh": "Invalid, expired or blacklisted refresh token."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK
        )