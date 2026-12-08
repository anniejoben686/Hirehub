
from django.urls import path

from .views import (
    ConversationListView,
    ConversationMessagesView,
    ConversationReadView,
)

urlpatterns = [

    path(
        "conversations/",
        ConversationListView.as_view(),
        name="conversation-list"
    ),

    path(
        "conversations/<int:pk>/messages/",
        ConversationMessagesView.as_view(),
        name="conversation-messages"
    ),

    path(
        "conversations/<int:pk>/read/",
        ConversationReadView.as_view(),
        name="conversation-read"
    ),

]
