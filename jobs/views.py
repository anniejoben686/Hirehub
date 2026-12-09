from django.db.models import F, Q
from django.utils import timezone

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Job, Skill
from .permissions import IsPlatformAdmin, IsRecruiterOrReadOnly, get_user_role
from .serializers import CategorySerializer, JobListSerializer, JobSerializer, SkillSerializer


class JobPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


def visible_jobs(user):
    jobs = Job.objects.select_related("company", "posted_by", "category").prefetch_related("skills")
    public = Q(status=Job.Status.PUBLISHED) & (Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()))
    if not user.is_authenticated:
        return jobs.filter(public)
    if get_user_role(user) in {"recruiter", "company_admin"}:
        return jobs.filter(public | Q(posted_by=user)).distinct()
    return jobs.filter(public)


class JobListCreateView(APIView):
    permission_classes = [IsRecruiterOrReadOnly]

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else super().get_permissions()

    def get(self, request):
        jobs = visible_jobs(request.user)
        for field in ("category", "job_type", "work_mode", "experience_level", "country_code"):
            value = request.query_params.get(field)
            if value:
                jobs = jobs.filter(**{f"{field}__iexact" if field == "country_code" else field: value})
        for parameter, lookup in (("skill", "skills__id"), ("location", "location__icontains"),
                                  ("salary_min", "salary_min__gte"), ("salary_max", "salary_max__lte")):
            value = request.query_params.get(parameter)
            if value:
                jobs = jobs.filter(**{lookup: value})
        if request.query_params.get("status") and get_user_role(request.user) in {"recruiter", "company_admin"}:
            jobs = jobs.filter(status=request.query_params["status"])
        search = request.query_params.get("search")
        if search:
            jobs = jobs.filter(Q(title__icontains=search) | Q(description__icontains=search)
                               | Q(company__name__icontains=search) | Q(location__icontains=search)
                               | Q(skills__name__icontains=search)).distinct()
        ordering = request.query_params.get("ordering", "-created_at")
        allowed = {"created_at", "-created_at", "title", "-title", "deadline", "-deadline",
                   "salary_min", "-salary_min", "salary_max", "-salary_max"}
        jobs = jobs.order_by(ordering if ordering in allowed else "-created_at")
        paginator = JobPagination()
        page = paginator.paginate_queryset(jobs, request)
        data = JobListSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

    def post(self, request):
        serializer = JobSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save(posted_by=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class JobDetailView(APIView):
    permission_classes = [IsRecruiterOrReadOnly]

    def get_permissions(self):
        return [AllowAny()] if self.request.method == "GET" else super().get_permissions()

    def get_object(self, pk, user):
        try:
            return visible_jobs(user).get(pk=pk)
        except Job.DoesNotExist:
            return None

    def get(self, request, pk):
        job = self.get_object(pk, request.user)
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        if job.status == Job.Status.PUBLISHED and (not request.user.is_authenticated or job.posted_by_id != request.user.id):
            Job.objects.filter(pk=job.pk).update(views_count=F("views_count") + 1)
            job.refresh_from_db()
        return Response(JobSerializer(job, context={"request": request}).data)

    def put(self, request, pk):
        return self.update(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update(request, pk, partial=True)

    def update(self, request, pk, partial):
        job = self.get_object(pk, request.user)
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        if job.posted_by_id != request.user.id:
            return Response({"detail": "You cannot update another recruiter's job."}, status=status.HTTP_403_FORBIDDEN)
        serializer = JobSerializer(job, data=request.data, partial=partial, context={"request": request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        job = self.get_object(pk, request.user)
        if job is None:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        if job.posted_by_id != request.user.id:
            return Response({"detail": "You cannot delete another recruiter's job."}, status=status.HTTP_403_FORBIDDEN)
        job.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublishJobView(APIView):
    permission_classes = [IsRecruiterOrReadOnly]

    def post(self, request, pk):
        try:
            job = Job.objects.select_related("company").get(pk=pk)
        except Job.DoesNotExist:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        if job.posted_by_id != request.user.id:
            return Response({"detail": "You cannot publish another recruiter's job."}, status=status.HTTP_403_FORBIDDEN)
        if job.deadline and job.deadline < timezone.localdate():
            return Response({"detail": "You cannot publish a job with an expired deadline."}, status=status.HTTP_400_BAD_REQUEST)
        if job.status == Job.Status.CLOSED:
            return Response({"detail": "A closed job cannot be published again."}, status=status.HTTP_400_BAD_REQUEST)
        if str(getattr(job.company, "status", "")).lower() != "verified":
            return Response({"detail": "Only recruiters from verified companies can publish jobs."}, status=status.HTTP_400_BAD_REQUEST)
        job.status = Job.Status.PUBLISHED
        job.save(update_fields=["status", "updated_at"])
        return Response({"message": "Job published successfully.", "job_id": job.pk, "status": job.status})


class CloseJobView(APIView):
    permission_classes = [IsRecruiterOrReadOnly]

    def post(self, request, pk):
        try:
            job = Job.objects.get(pk=pk)
        except Job.DoesNotExist:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        if job.posted_by_id != request.user.id:
            return Response({"detail": "You cannot close another recruiter's job."}, status=status.HTTP_403_FORBIDDEN)
        if job.status == Job.Status.CLOSED:
            return Response({"detail": "This job is already closed."}, status=status.HTTP_400_BAD_REQUEST)
        job.status = Job.Status.CLOSED
        job.save(update_fields=["status", "updated_at"])
        return Response({"message": "Job closed successfully.", "job_id": job.pk, "status": job.status})


class SimilarJobsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        try:
            job = Job.objects.get(pk=pk, status=Job.Status.PUBLISHED)
        except Job.DoesNotExist:
            return Response({"detail": "Job not found."}, status=status.HTTP_404_NOT_FOUND)
        conditions = Q()
        if job.category_id:
            conditions |= Q(category_id=job.category_id)
        if job.skills.exists():
            conditions |= Q(skills__in=job.skills.all())
        if not conditions:
            return Response([])
        similar = Job.objects.filter(status=Job.Status.PUBLISHED).filter(
            Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate())
        ).exclude(pk=job.pk).filter(conditions).select_related("company", "category").prefetch_related("skills").distinct()
        paginator = JobPagination()
        page = paginator.paginate_queryset(similar, request)
        return paginator.get_paginated_response(JobListSerializer(page, many=True, context={"request": request}).data)


class CategoryListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        return Response(CategorySerializer(Category.objects.all(), many=True).data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CategoryDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    def put(self, request, pk):
        try:
            category = Category.objects.get(pk=pk)
        except Category.DoesNotExist:
            return Response({"detail": "Category not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CategorySerializer(category, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            category = Category.objects.get(pk=pk)
        except Category.DoesNotExist:
            return Response({"detail": "Category not found."}, status=status.HTTP_404_NOT_FOUND)
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SkillListCreateView(APIView):
    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        return Response(SkillSerializer(Skill.objects.all(), many=True).data)

    def post(self, request):
        serializer = SkillSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class SkillDetailView(APIView):
    permission_classes = [IsPlatformAdmin]

    def put(self, request, pk):
        try:
            skill = Skill.objects.get(pk=pk)
        except Skill.DoesNotExist:
            return Response({"detail": "Skill not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = SkillSerializer(skill, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            skill = Skill.objects.get(pk=pk)
        except Skill.DoesNotExist:
            return Response({"detail": "Skill not found."}, status=status.HTTP_404_NOT_FOUND)
        skill.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
