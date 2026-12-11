
from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from accounts.models import User
from companies.models import Company, CompanyMember
from jobs.models import Job


class JobManagementTests(APITestCase):

    def setUp(self):
        self.client = APIClient()

        # Create users
        self.recruiter = User.objects.create_user(
            email="recruiter@test.com",
            password="TestPass123!",
            first_name="Test",
            last_name="Recruiter",
        )

        self.other_user = User.objects.create_user(
            email="other@test.com",
            password="TestPass123!",
            first_name="Other",
            last_name="User",
        )

        # Create verified company
        self.company = Company.objects.create(
            name="Test Company",
            slug="test-company",
            country_code="IN",
            city="Kochi",
            industry="IT",
            size="11-50",
            status=Company.Status.VERIFIED,
            created_by=self.recruiter,
        )

        # Add recruiter as company member
        CompanyMember.objects.create(
            company=self.company,
            user=self.recruiter,
            role_in_company=CompanyMember.Role.RECRUITER,
        )

        # Job data
        self.job_data = {
            "company": self.company.id,
            "title": "Python Developer",
            "description": "Python developer required.",
            "category": None,
            "skills": [],
            "location": "Kochi",
            "country_code": "",
            "job_type": "FULL_TIME",
            "work_mode": "ONSITE",
            "experience_level": "ENTRY",
            "salary_min": "20000",
            "salary_max": "40000",
            "salary_currency": "INR",
            "openings": 2,
            "deadline": (
                timezone.localdate() + timedelta(days=30)
            ).isoformat(),
        }

    def create_job(self):
        self.client.force_authenticate(user=self.recruiter)

        response = self.client.post(
            "/api/jobs/",
            self.job_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        return response.data["id"]

    def test_public_job_list(self):
        response = self.client.get("/api/jobs/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_company_recruiter_can_create_job(self):
        self.client.force_authenticate(user=self.recruiter)

        response = self.client.post(
            "/api/jobs/",
            self.job_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(Job.objects.count(), 1)

    def test_non_member_cannot_create_job(self):
        self.client.force_authenticate(user=self.other_user)

        response = self.client.post(
            "/api/jobs/",
            self.job_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_recruiter_can_publish_job(self):
        job_id = self.create_job()

        response = self.client.post(
            f"/api/jobs/{job_id}/publish/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        job = Job.objects.get(id=job_id)

        self.assertEqual(
            job.status,
            Job.Status.PUBLISHED,
        )

    def test_recruiter_can_close_job(self):
        job_id = self.create_job()

        response = self.client.post(
            f"/api/jobs/{job_id}/close/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        job = Job.objects.get(id=job_id)

        self.assertEqual(
            job.status,
            Job.Status.CLOSED,
        )

    def test_recruiter_can_update_own_company_job(self):
        job_id = self.create_job()

        response = self.client.patch(
            f"/api/jobs/{job_id}/",
            {"title": "Senior Python Developer"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        job = Job.objects.get(id=job_id)

        self.assertEqual(
            job.title,
            "Senior Python Developer",
        )

    def test_recruiter_can_delete_own_company_job(self):
        job_id = self.create_job()

        response = self.client.delete(
            f"/api/jobs/{job_id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertFalse(
            Job.objects.filter(id=job_id).exists()
        )

    def test_invalid_salary_range_is_rejected(self):
        self.client.force_authenticate(user=self.recruiter)

        invalid_data = self.job_data.copy()
        invalid_data["salary_min"] = "50000"
        invalid_data["salary_max"] = "20000"

        response = self.client.post(
            "/api/jobs/",
            invalid_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_unverified_company_cannot_publish_job(self):
        job_id = self.create_job()

        self.company.status = Company.Status.PENDING
        self.company.save()

        response = self.client.post(
            f"/api/jobs/{job_id}/publish/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
