from django.urls import path
from . import views

urlpatterns = [
    path("agent/chat/", views.agent_chat, name="agent_chat"),
    path("agent/conversations/<str:conversation_id>/", views.agent_conversation, name="agent_conversation"),
]
