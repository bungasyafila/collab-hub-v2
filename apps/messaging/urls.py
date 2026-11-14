from django.urls import path

from . import views

urlpatterns = [path("", views.inbox, name="inbox"), path("start/", views.start_conversation, name="message-start"), path("group/create/", views.group_create, name="group-conversation-create"), path("<int:conversation_id>/", views.conversation_detail, name="conversation-detail")]
