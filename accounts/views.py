from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError
from django.shortcuts import get_object_or_404
from django.db import transaction

from accounts.serializers import (
    CandidateRegistrationSerializer,
    EmailLoginSerializer,
    LogoutSerializer,
    CandidateProfileSerializer,
    EducationSerializer,
    AdminUserListSerializer,
    RoleSerializer,
    PermissionSerializer,
)
from accounts.models import User, CandidateProfile, Role, Permission
from accounts.permissions import HasPermission, HasRolePermission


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

class AdminRoleListView(APIView):

    permission_classes = [HasPermission("roles.view")]

    def get(self, request):

        roles = Role.objects.prefetch_related("permissions").all()

        serializer = RoleSerializer(roles, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

class AdminPermissionListView(APIView):

    permission_classes = [HasPermission("roles.view")]

    def get(self, request):

        permissions = Permission.objects.all().order_by("module", "codename")

        serializer = PermissionSerializer(permissions, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

class AdminRoleCreateView(APIView):

    permission_classes = [HasPermission("roles.create")]

    def post(self, request):

        serializer = RoleSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(is_system=False)

            return Response(
                {
                    "message": "Role created successfully",
                    "role": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class AdminUserListView(APIView):

    permission_classes = [HasRolePermission("ADMIN", "users.view")]

    def get(self, request):
        users = User.objects.select_related("role").order_by("id")
        serializer = AdminUserListSerializer(users, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

class AdminRoleDetailView(APIView):

    def get_permissions(self):

        if self.request.method == "PUT":
            return [HasPermission("roles.update")()]

        if self.request.method == "DELETE":
            return [HasPermission("roles.delete")()]

        return super().get_permissions()

    def put(self, request, pk):

        role = get_object_or_404(Role, id=pk)

        if role.is_system:
            return Response(
                {"error": "System roles cannot be modified."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = RoleSerializer(
            role,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save(is_system=False)

            return Response(
                {
                    "message": "Role updated successfully",
                    "role": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        role = get_object_or_404(Role, id=pk)

        if role.is_system:
            return Response(
                {"error": "System roles cannot be deleted."},
                status=status.HTTP_403_FORBIDDEN
            )

        if role.users.exists():
            return Response(
                {
                    "error": "This role is assigned to users. "
                            "Reassign those users before deleting it."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        role.delete()

        return Response(
            {"message": "Role deleted successfully"},
            status=status.HTTP_200_OK
        )

class AdminRolePermissionView(APIView):

    permission_classes = [HasPermission("roles.assign")]

    def put(self, request, pk):

        role = get_object_or_404(Role, id=pk)

        if role.is_system:
            return Response(
                {"error": "System role permissions cannot be modified."},
                status=status.HTTP_403_FORBIDDEN
            )

        permission_ids = request.data.get("permission_ids")

        if not isinstance(permission_ids, list):
            return Response(
                {"error": "permission_ids must be a list."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not all(
            type(permission_id) is int and permission_id > 0
            for permission_id in permission_ids
        ):
            return Response(
                {"error": "All permission IDs must be positive integers."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(permission_ids) != len(set(permission_ids)):
            return Response(
                {"error": "Duplicate permission IDs are not allowed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        permissions = Permission.objects.filter(id__in=permission_ids)

        if permissions.count() != len(permission_ids):
            return Response(
                {"error": "One or more permission IDs do not exist."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            role.permissions.set(permissions)

        serializer = RoleSerializer(role)

        return Response(
            {
                "message": "Role permissions updated successfully",
                "role": serializer.data
            },
            status=status.HTTP_200_OK
        )

class AdminUserRoleAssignmentView(APIView):

    permission_classes = [HasRolePermission("ADMIN", "roles.assign")]

    def put(self, request, user_id):

        user = get_object_or_404(User, id=user_id)

        role_id = request.data.get("role_id")

        if type(role_id) is not int or role_id <= 0:
            return Response(
                {"error": "A valid role_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        role = get_object_or_404(Role, id=role_id)

        if role.name == "ADMIN":
            return Response(
                {
                    "error": (
                        "ADMIN accounts must be created through the "
                        "createsuperuser workflow."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Prevent changing the role of a platform superuser
        if user.is_superuser and role.name != "ADMIN":
            return Response(
                {"error": "Cannot change the role of a platform superuser."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Prevent removing the last active administrator
        if (
            user.is_active
            and user.role
            and user.role.name == "ADMIN"
            and role.name != "ADMIN"
        ):
            active_admins = User.objects.filter(
                role__name="ADMIN",
                is_active=True
            ).count()

            if active_admins <= 1:
                return Response(
                    {
                        "error": "Cannot remove the last active administrator."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        user.role = role
        user.save(update_fields=["role"])

        return Response(
            {
                "message": "User role assigned successfully.",
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "role": user.role.name
                }
            },
            status=status.HTTP_200_OK
        )


class CandidateEducationListCreateView(APIView):

    def get_permissions(self):
        if self.request.method == "GET":
            return [HasPermission("profile.view")()]

        if self.request.method == "POST":
            return [HasPermission("profile.update")()]

        return super().get_permissions()

    def get(self, request):
        candidate = get_object_or_404(CandidateProfile, user=request.user)
        education_records = candidate.education.all()
        serializer = EducationSerializer(education_records, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        candidate = get_object_or_404(CandidateProfile, user=request.user)
        serializer = EducationSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(candidate=candidate)
            return Response(
                {
                    "message": "Education record created successfully",
                    "education": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CandidateEducationDetailView(APIView):

    def get_permissions(self):
        if self.request.method == "GET":
            return [HasPermission("profile.view")()]

        if self.request.method in ["PUT", "PATCH", "DELETE"]:
            return [HasPermission("profile.update")()]

        return super().get_permissions()

    def get_education(self, request, pk):
        candidate = get_object_or_404(CandidateProfile, user=request.user)
        return get_object_or_404(candidate.education, pk=pk)

    def get(self, request, pk):
        education = self.get_education(request, pk)
        serializer = EducationSerializer(education)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        return self.update(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update(request, pk, partial=True)

    def update(self, request, pk, partial):
        education = self.get_education(request, pk)
        serializer = EducationSerializer(
            education,
            data=request.data,
            partial=partial
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Education record updated successfully",
                    "education": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        education = self.get_education(request, pk)
        education.delete()
        return Response(
            {"message": "Education record deleted successfully"},
            status=status.HTTP_200_OK
        )
