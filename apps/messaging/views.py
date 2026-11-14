from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Max, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.notifications.models import Notification
from .forms import GroupConversationForm, MessageForm
from .models import Conversation, ConversationMember, Message

User = get_user_model()


@login_required
def inbox(request):
    conversations = Conversation.objects.filter(memberships__user=request.user).annotate(last_message_at=Max("messages__created_at"), member_count=Count("memberships", distinct=True)).prefetch_related("memberships__user").order_by("-last_message_at", "-updated_at")
    return render(request, "messaging/inbox.html", {"conversations": conversations})


@login_required
def start_conversation(request):
    if request.method != "POST":
        return redirect("people-search")
    recipient = get_object_or_404(User, pk=request.POST.get("user_id"))
    if recipient == request.user:
        messages.error(request, "Kamu tidak dapat memulai percakapan dengan akun sendiri.")
        return redirect("public-profile", user_id=recipient.pk)
    with transaction.atomic():
        direct_key = ":".join(str(pk) for pk in sorted((request.user.pk, recipient.pk)))
        conversation, created = Conversation.objects.get_or_create(direct_key=direct_key, defaults={"is_group": False})
        if created:
            ConversationMember.objects.bulk_create([ConversationMember(conversation=conversation, user=request.user), ConversationMember(conversation=conversation, user=recipient)])
    return redirect("conversation-detail", conversation_id=conversation.pk)


@login_required
def group_create(request):
    form = GroupConversationForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            conversation = Conversation.objects.create(title=form.cleaned_data["title"], is_group=True)
            ConversationMember.objects.bulk_create([ConversationMember(conversation=conversation, user=request.user), *[ConversationMember(conversation=conversation, user=user) for user in form.cleaned_data["members"]]])
        return redirect("conversation-detail", conversation_id=conversation.pk)
    return render(request, "messaging/group_form.html", {"form": form})


@login_required
def conversation_detail(request, conversation_id):
    conversation = get_object_or_404(Conversation, pk=conversation_id)
    membership = ConversationMember.objects.filter(conversation=conversation, user=request.user).first()
    if membership is None:
        return HttpResponseForbidden("Percakapan ini hanya dapat diakses oleh anggotanya.")
    membership.last_read_at = timezone.now()
    membership.save(update_fields=["last_read_at"])
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        message = form.save(commit=False)
        message.conversation = conversation
        message.sender = request.user
        message.save()
        conversation.save(update_fields=["updated_at"])
        for member in conversation.memberships.exclude(user=request.user).select_related("user"):
            Notification.objects.create(recipient=member.user, actor=request.user, kind=Notification.Kind.MESSAGE, message=f"Pesan baru dari {request.user.get_full_name() or request.user.username}.", url=f"/messages/{conversation.pk}/")
        return redirect("conversation-detail", conversation_id=conversation.pk)
    messages_qs = conversation.messages.select_related("sender")
    return render(request, "messaging/detail.html", {"conversation": conversation, "messages_list": messages_qs, "form": form})
