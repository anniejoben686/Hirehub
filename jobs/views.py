from django.db.models import Q, F
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.pagination import PageNumberPagination

from .models import Job
from .serializers import JobSerializer, JobListSerializer
from .permissions import IsRecruiterOrReadOnly, get_user_role


class JobPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class JobViewSet(viewsets.ModelViewSet):
    """
    Job management APIs.

    GET     /api/jobs/
    POST    /api/jobs/
    GET     /api/jobs/<id>/
    PUT     /api/jobs/<id>/
    PATCH   /api/jobs/<id>/
    DELETE  /api/jobs/<id>/

    POST    /api/jobs/<id>/publish/
    POST    /api/jobs/<id>/close/
    GET     /api/jobs/<id>/similar/
    """

    serializer_class = JobSerializer
    permission_classes = [IsRecruiterOrReadOnly]
    pagination_class = JobPagination

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = [
        "category",
        "job_type",
        "work_mode",
        "experience_level",
        "country_code",
        "status",
    ]

    search_fields = [
        "title",
        "description",
        "company__name",
        "location",
        "skills__name",
    ]

    ordering_fields = [
        "created_at",
        "title",
        "deadline",
        "salary_min",
        "salary_max",
    ]

    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user

        queryset = (
            Job.objects
            .select_related(
                "company",
                "posted_by",
                "category",
            )
            .prefetch_related("skills")
        )

        # Public users can see published jobs only.
        if not user.is_authenticated:
            return queryset.filter(
                status=Job.Status.PUBLISHED,
                deadline__gte=timezone.localdate()
            )

        # Recruiters can also see their own draft and closed jobs.
        if get_user_role(user) in {
            "recruiter",
            "company_admin",
        }:
            return queryset.filter(
                Q(status=Job.Status.PUBLISHED)
                | Q(posted_by=user)
            ).distinct()

        return queryset.filter(
            status=Job.Status.PUBLISHED,
            deadline__gte=timezone.localdate()
        )

    def get_permissions(self):
        if self.action in ["list", "retrieve", "similar"]:
            return [AllowAny()]

        return [permission() for permission in self.permission_classes]

    def get_serializer_class(self):
        if self.action == "list":
            return JobListSerializer

        return JobSerializer

    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        # Increment views only for published jobs viewed by others.
        if (
            instance.status == Job.Status.PUBLISHED
            and (
                not request.user.is_authenticated
                or instance.posted_by_id != request.user.id
            )
        ):
            Job.objects.filter(pk=instance.pk).update(
                views_count=F("views_count") + 1
            )

            instance.refresh_from_db()

        serializer = self.get_serializer(instance)

        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        job = self.get_object()

        if job.posted_by_id != request.user.id:
            return Response(
                {"detail": "You cannot publish another recruiter's job."},
                status=status.HTTP_403_FORBIDDEN
            )

        if job.deadline < timezone.localdate():
            return Response(
                {"detail": "You cannot publish a job with an expired deadline."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if job.status == Job.Status.CLOSED:
            return Response(
                {"detail": "A closed job cannot be published again."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Company approval check will be added after aligning
        # this code with the actual Company.status choices.
        job.status = Job.Status.PUBLISHED
        job.save(update_fields=["status"])

        return Response(
            {
                "message": "Job published successfully.",
                "job_id": job.id,
                "status": job.status,
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        job = self.get_object()

        if job.posted_by_id != request.user.id:
            return Response(
                {"detail": "You cannot close another recruiter's job."},
                status=status.HTTP_403_FORBIDDEN
            )

        if job.status == Job.Status.CLOSED:
            return Response(
                {"detail": "This job is already closed."},
                status=status.HTTP_400_BAD_REQUEST
            )

        job.status = Job.Status.CLOSED
        job.save(update_fields=["status"])

        return Response(
            {
                "message": "Job closed successfully.",
                "job_id": job.id,
                "status": job.status,
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=["get"])
    def similar(self, request, pk=None):
        job = self.get_object()

        similar_jobs = Job.objects.filter(
            status=Job.Status.PUBLISHED,
            deadline__gte=timezone.localdate()
        ).exclude(pk=job.pk)

        conditions = Q()

        if job.category_id:
            conditions |= Q(category_id=job.category_id)

        if job.skills.exists():
            conditions |= Q(skills__in=job.skills.all())

        if not conditions:
            return Response([], status=status.HTTP_200_OK)

        similar_jobs = (
            similar_jobs
            .filter(conditions)
            .select_related("company", "category")
            .prefetch_related("skills")
            .distinct()
            .order_by("-created_at")
        )

        page = self.paginate_queryset(similar_jobs)

        if page is not None:
            serializer = JobListSerializer(
                page,
                many=True,
                context=self.get_serializer_context()
            )
            return self.get_paginated_response(serializer.data)

        serializer = JobListSerializer(
            similar_jobs,
            many=True,
            context=self.get_serializer_context()
        )

        return Response(serializer.data)