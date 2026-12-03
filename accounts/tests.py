
from django.test import TestCase, RequestFactory
from accounts.models import User, Role, Permission
from accounts.permissions import HasPermission


class HasPermissionTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Create the permission
        self.job_create_permission = Permission.objects.create(
            codename="jobs.create",
            name="Create jobs",
            module="jobs"
        )

        # Create a role and assign the permission
        self.recruiter_role = Role.objects.create(
            name="TEST_RECRUITER"
        )
        self.recruiter_role.permissions.add(
            self.job_create_permission
        )

        # Create a user with that role
        self.recruiter = User.objects.create_user(
            username="test_recruiter",
            email="recruiter@test.com",
            password="TestPassword123!",
            role=self.recruiter_role
        )

        # Create another role without the permission
        self.candidate_role = Role.objects.create(
            name="TEST_CANDIDATE"
        )

        self.candidate = User.objects.create_user(
            username="test_candidate",
            email="candidate@test.com",
            password="TestPassword123!",
            role=self.candidate_role
        )

    def test_user_with_permission_is_allowed(self):
        request = self.factory.get("/")
        request.user = self.recruiter

        permission = HasPermission("jobs.create")()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_user_without_permission_is_denied(self):
        request = self.factory.get("/")
        request.user = self.candidate

        permission = HasPermission("jobs.create")()

        self.assertFalse(
            permission.has_permission(request, None)
        )
