from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import User
from notifications.models import Notification

from .models import Message


def is_admin(user):
    return user.is_superuser or user.role == User.Role.ADMIN


def chat_partners(user):
    """Admin <-> trainers, trainer <-> admin and own students, student <-> own trainers."""
    active = User.objects.filter(is_active=True)
    if is_admin(user):
        return active.filter(role=User.Role.TRAINER)
    if user.role == User.Role.TRAINER:
        return active.filter(
            Q(role=User.Role.ADMIN)
            | Q(is_superuser=True)
            | Q(student_profile__batches__trainer__user=user)
        ).distinct()
    if user.role == User.Role.STUDENT:
        return active.filter(trainer_profile__batches__students__user=user).distinct()
    raise PermissionDenied


def _conversation(me, other):
    return Message.objects.filter(
        Q(sender=me, recipient=other) | Q(sender=other, recipient=me)
    )


@login_required
def chat_home(request):
    partners = list(chat_partners(request.user))
    unread = dict(
        Message.objects.filter(recipient=request.user, is_read=False)
        .values_list("sender")
        .annotate(n=Count("id"))
    )
    for person in partners:
        person.unread = unread.get(person.pk, 0)

    admins = [p for p in partners if is_admin(p)]
    students = [p for p in partners if not is_admin(p) and p.role == User.Role.STUDENT]
    trainers = [p for p in partners if not is_admin(p) and p.role == User.Role.TRAINER]
    if request.user.role == User.Role.TRAINER and not request.user.is_superuser:
        sections = [("Admin", admins), ("Students", students)]
    else:
        sections = [("Trainers", trainers)]
    return render(request, "chat/home.html", {"sections": sections})


@login_required
def chat_thread(request, user_id):
    other = get_object_or_404(chat_partners(request.user), pk=user_id)

    if request.method == "POST":
        body = request.POST.get("body", "").strip()[:2000]
        if body:
            Message.objects.create(sender=request.user, recipient=other, body=body)
            name = request.user.get_full_name() or request.user.username
            Notification.objects.create(
                user=other,
                message=f"New message from {name}",
                link=reverse("chat_thread", args=[request.user.pk]),
            )
        return redirect("chat_thread", user_id=other.pk)

    Message.objects.filter(sender=other, recipient=request.user, is_read=False).update(
        is_read=True
    )
    items = list(_conversation(request.user, other))
    return render(
        request,
        "chat/thread.html",
        {
            "other": other,
            "chat_messages": items,
            "last_id": items[-1].pk if items else 0,
        },
    )


@login_required
def chat_poll(request, user_id):
    other = get_object_or_404(chat_partners(request.user), pk=user_id)
    after = request.GET.get("after", "0")
    after = int(after) if after.isdigit() else 0
    Message.objects.filter(sender=other, recipient=request.user, is_read=False).update(
        is_read=True
    )
    items = [
        {
            "id": m.pk,
            "mine": m.sender_id == request.user.pk,
            "body": m.body,
            "time": m.created_at.strftime("%d %b, %H:%M"),
        }
        for m in _conversation(request.user, other).filter(pk__gt=after)
    ]
    return JsonResponse({"items": items})