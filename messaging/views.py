
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from companies.models import CompanyMember

from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from .pagination import MessagePagination


# List conversations of logged-in candidate or company recruiter
class ConversationListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        conversations = Conversation.objects.filter(
            application__candidate=request.user
        ) | Conversation.objects.filter(
            application__job__company__members__user=request.user,
            application__job__company__members__role_in_company__in=[
                "RECRUITER",
                "COMPANY_ADMIN"
            ]
        )

        conversations = conversations.distinct().order_by("-created_at")

        paginator = MessagePagination()
        page = paginator.paginate_queryset(
            conversations,
            request,
            view=self
        )

        serializer = ConversationSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )


# Get conversation only if user is the candidate or same company recruiter
def get_user_conversation(request, pk):

    conversation = Conversation.objects.filter(
        id=pk
    ).select_related(
        "application",
        "application__job",
        "application__job__company"
    ).first()

    if not conversation:
        return None

    application = conversation.application

    is_candidate = application.candidate_id == request.user.id

    is_recruiter = CompanyMember.objects.filter(
        company=application.job.company,
        user=request.user,
        role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
    ).exists()

    if is_candidate or is_recruiter:
        return conversation

    return None


# List messages of a conversation
class ConversationMessagesView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        conversation = get_user_conversation(request, pk)

        if not conversation:
            return Response(
                {"error": "Conversation not found or access denied."},
                status=status.HTTP_404_NOT_FOUND
            )

        messages = Message.objects.filter(
            conversation=conversation
        ).order_by("sent_at")

        paginator = MessagePagination()
        page = paginator.paginate_queryset(
            messages,
            request,
            view=self
        )

        serializer = MessageSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )

    # Send a message in a conversation
    def post(self, request, pk):

        conversation = get_user_conversation(request, pk)

        if not conversation:
            return Response(
                {"error": "Conversation not found or access denied."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = MessageSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        message = serializer.save(
            conversation=conversation,
            sender=request.user
        )

        application = conversation.application

        # Notify the candidate when recruiter sends a message
        if application.candidate_id != request.user.id:

            from notifications.models import Notification

            Notification.objects.create(
                recipient=application.candidate,
                title="New Message",
                message="You have received a new message.",
                notification_type="Message"
            )

        else:

            # Notify recruiters of the same company
            from notifications.models import Notification

            recruiters = CompanyMember.objects.filter(
                company=application.job.company,
                role_in_company__in=["RECRUITER", "COMPANY_ADMIN"]
            ).exclude(
                user=request.user
            ).select_related("user")

            for member in recruiters:

                Notification.objects.create(
                    recipient=member.user,
                    title="New Message",
                    message="A candidate has sent a new message.",
                    notification_type="Message"
                )

        return Response(
            MessageSerializer(message).data,
            status=status.HTTP_201_CREATED
        )


# Mark conversation messages as read
class ConversationReadView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        conversation = get_user_conversation(request, pk)

        if not conversation:
            return Response(
                {"error": "Conversation not found or access denied."},
                status=status.HTTP_404_NOT_FOUND
            )

        updated_count = Message.objects.filter(
            conversation=conversation,
            is_read=False
        ).exclude(
            sender=request.user
        ).update(is_read=True)

        return Response(
            {
                "message": "Conversation marked as read.",
                "updated_count": updated_count
            },
            status=status.HTTP_200_OK
        )
