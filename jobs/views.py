
from django.db.models import Q, F
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Job, Category, Skill
from .serializers import (
    JobSerializer,
    JobListSerializer,
    CategorySerializer,
    SkillSerializer,
)
from .permissions import (
    IsRecruiterOrReadOnly,
    IsPlatformAdmin,
    get_user_role,
)
from .filters import JobFilter
from .pagination import JobPagination


# --------------------------------------------------
# COMMON JOB QUERYSET
# --------------------------------------------------

def visible_jobs(user):

    today = timezone.localdate()

    public_jobs = Job.objects.filter(
        status="PUBLISHED"
    ).filter(
        Q(deadline__isnull=True) |
        Q(deadline__gte=today)
    )

    if user and user.is_authenticated:

        role = get_user_role(user)

        if role in ["recruiter", "company_admin"]:

            own_jobs = Job.objects.filter(
                posted_by=user
            )

            queryset = (
                public_jobs | own_jobs
            ).distinct()

        else:
            queryset = public_jobs

    else:
        queryset = public_jobs

    return queryset.select_related(
        "company",
        "posted_by",
        "category"
    ).prefetch_related(
        "skills"
    )


# --------------------------------------------------
# JOB LIST AND CREATE
# --------------------------------------------------

class JobListCreateView(APIView):

    permission_classes = [IsRecruiterOrReadOnly]

    def get(self, request):

        queryset = visible_jobs(request.user)

        # Apply custom filters
        job_filter = JobFilter(
            request.query_params,
            queryset=queryset
        )

        queryset = job_filter.qs

        # Search
        search_query = request.query_params.get("search")

        if search_query:

            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(company__name__icontains=search_query) |
                Q(location__icontains=search_query) |
                Q(skills__name__icontains=search_query)
            ).distinct()

        # Status filtering for recruiters and company admins
        requested_status = request.query_params.get("status")

        if requested_status and get_user_role(request.user) in [
            "recruiter",
            "company_admin"
        ]:

            queryset = queryset.filter(
                status=requested_status.upper()
            )

        # Ordering
        ordering = request.query_params.get(
            "ordering",
            "-created_at"
        )

        allowed_ordering = [
            "created_at",
            "-created_at",
            "title",
            "-title",
            "deadline",
            "-deadline",
            "salary_min",
            "-salary_min",
            "salary_max",
            "-salary_max",
            "views_count",
            "-views_count",
        ]

        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)

        # Pagination
        paginator = JobPagination()

        page = paginator.paginate_queryset(
            queryset,
            request
        )

        serializer = JobListSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )

    def post(self, request):

        serializer = JobSerializer(
            data=request.data
        )

        if serializer.is_valid():

            job = serializer.save(
                posted_by=request.user
            )

            return Response(
                JobSerializer(job).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# --------------------------------------------------
# JOB DETAIL, UPDATE AND DELETE
# --------------------------------------------------

class JobDetailView(APIView):

    permission_classes = [IsRecruiterOrReadOnly]

    def get_object(self, pk, user):

        return get_object_or_404(
            visible_jobs(user),
            pk=pk
        )

    def get(self, request, pk):

        job = self.get_object(
            pk,
            request.user
        )

        # Increase views except when the job owner views it
        if (
            job.status == "PUBLISHED"
            and job.posted_by_id != request.user.id
        ):

            Job.objects.filter(pk=job.pk).update(
                views_count=F("views_count") + 1
            )

            job.refresh_from_db()

        serializer = JobSerializer(job)

        return Response(serializer.data)

    def put(self, request, pk):

        job = self.get_object(
            pk,
            request.user
        )

        if job.posted_by_id != request.user.id:

            return Response(
                {"error": "You cannot update this job."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = JobSerializer(
            job,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def patch(self, request, pk):

        job = self.get_object(
            pk,
            request.user
        )

        if job.posted_by_id != request.user.id:

            return Response(
                {"error": "You cannot update this job."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = JobSerializer(
            job,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        job = self.get_object(
            pk,
            request.user
        )

        if job.posted_by_id != request.user.id:

            return Response(
                {"error": "You cannot delete this job."},
                status=status.HTTP_403_FORBIDDEN
            )

        job.delete()

        return Response(
            {"message": "Job deleted successfully."},
            status=status.HTTP_200_OK
        )


# --------------------------------------------------
# PUBLISH JOB
# --------------------------------------------------

class PublishJobView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        job = get_object_or_404(
            Job,
            pk=pk
        )

        if job.posted_by_id != request.user.id:

            return Response(
                {"error": "You cannot publish this job."},
                status=status.HTTP_403_FORBIDDEN
            )

        if job.deadline and job.deadline < timezone.localdate():

            return Response(
                {"error": "Cannot publish a job with an expired deadline."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if job.company.status != "VERIFIED":

            return Response(
                {
                    "message": (
                        "Your company is awaiting platform verification. "
                        "Jobs can be published after an administrator verifies it."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        if job.status == "CLOSED":

            return Response(
                {"error": "A closed job cannot be published."},
                status=status.HTTP_400_BAD_REQUEST
            )

        job.status = "PUBLISHED"
        job.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "message": "Job published successfully.",
                "job": JobSerializer(job).data
            },
            status=status.HTTP_200_OK
        )


# --------------------------------------------------
# CLOSE JOB
# --------------------------------------------------

class CloseJobView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        job = get_object_or_404(
            Job,
            pk=pk
        )

        if job.posted_by_id != request.user.id:

            return Response(
                {"error": "You cannot close this job."},
                status=status.HTTP_403_FORBIDDEN
            )

        if job.status == "CLOSED":

            return Response(
                {"message": "Job is already closed."},
                status=status.HTTP_200_OK
            )

        job.status = "CLOSED"

        job.save(
            update_fields=["status", "updated_at"]
        )

        return Response(
            {
                "message": "Job closed successfully.",
                "job": JobSerializer(job).data
            },
            status=status.HTTP_200_OK
        )


# --------------------------------------------------
# SIMILAR JOBS
# --------------------------------------------------

class SimilarJobsView(APIView):

    permission_classes = [AllowAny]

    def get(self, request, pk):

        job = get_object_or_404(
            Job,
            pk=pk
        )

        queryset = visible_jobs(request.user).exclude(
            pk=job.pk
        )

        if job.category_id:

            queryset = queryset.filter(
                Q(category=job.category) |
                Q(skills__in=job.skills.all())
            ).distinct()

        else:

            queryset = queryset.filter(
                skills__in=job.skills.all()
            ).distinct()

        paginator = JobPagination()

        page = paginator.paginate_queryset(
            queryset,
            request
        )

        serializer = JobListSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# --------------------------------------------------
# CATEGORY LIST AND CREATE (ADMIN)
# --------------------------------------------------

class CategoryListCreateView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        categories = Category.objects.all()

        serializer = CategorySerializer(
            categories,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        serializer = CategorySerializer(
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# --------------------------------------------------
# CATEGORY DETAIL (ADMIN)
# --------------------------------------------------

class CategoryDetailView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get_object(self, pk):

        return get_object_or_404(
            Category,
            pk=pk
        )

    def get(self, request, pk):

        category = self.get_object(pk)

        serializer = CategorySerializer(category)

        return Response(serializer.data)

    def put(self, request, pk):

        category = self.get_object(pk)

        serializer = CategorySerializer(
            category,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def patch(self, request, pk):

        category = self.get_object(pk)

        serializer = CategorySerializer(
            category,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        category = self.get_object(pk)

        category.delete()

        return Response(
            {"message": "Category deleted successfully."},
            status=status.HTTP_200_OK
        )


# --------------------------------------------------
# SKILL LIST AND CREATE (ADMIN)
# --------------------------------------------------

class SkillListCreateView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get(self, request):

        skills = Skill.objects.all()

        serializer = SkillSerializer(
            skills,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        serializer = SkillSerializer(
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# --------------------------------------------------
# SKILL DETAIL (ADMIN)
# --------------------------------------------------

class SkillDetailView(APIView):

    permission_classes = [IsPlatformAdmin]

    def get_object(self, pk):

        return get_object_or_404(
            Skill,
            pk=pk
        )

    def get(self, request, pk):

        skill = self.get_object(pk)

        serializer = SkillSerializer(skill)

        return Response(serializer.data)

    def put(self, request, pk):

        skill = self.get_object(pk)

        serializer = SkillSerializer(
            skill,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def patch(self, request, pk):

        skill = self.get_object(pk)

        serializer = SkillSerializer(
            skill,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            serializer.save()

            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        skill = self.get_object(pk)

        skill.delete()

        return Response(
            {"message": "Skill deleted successfully."},
            status=status.HTTP_200_OK
        )
