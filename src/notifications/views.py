from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timesince import timesince
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    items = request.user.notifications.all()[:100]
    return render(request, "notifications/list.html", {"items": items})


@login_required
def notification_api(request):
    qs = request.user.notifications.all()
    unread = qs.filter(is_read=False).count()
    items = [
        {
            "message": n.message,
            "read": n.is_read,
            "time": timesince(n.created_at).split(",")[0] + " ago",
            "url": f"/notifications/{n.pk}/open/",
        }
        for n in qs[:8]
    ]
    return JsonResponse({"unread": unread, "items": items})


@login_required
def notification_open(request, pk):
    n = get_object_or_404(Notification, pk=pk, user=request.user)
    if not n.is_read:
        n.is_read = True
        n.save(update_fields=["is_read"])
    if n.link.startswith("/") and not n.link.startswith("//"):
        return redirect(n.link)
    return redirect("notification_list")


@login_required
@require_POST
def notification_read_all(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return redirect("notification_list")
