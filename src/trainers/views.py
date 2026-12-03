from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import admin_required

from .forms import TrainerForm
from .models import Trainer


@admin_required
def trainer_list(request):
    q = request.GET.get("q", "").strip()
    trainers = Trainer.objects.select_related("user").order_by("-id")
    if q:
        trainers = trainers.filter(
            Q(trainer_id__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(user__email__icontains=q)
            | Q(user__username__icontains=q)
            | Q(specialization__icontains=q)
        )
    return render(request, "trainers/trainer_list.html", {"trainers": trainers, "q": q})


@admin_required
def trainer_add(request):
    form = TrainerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Trainer added.")
        return redirect("trainer_list")
    return render(
        request, "trainers/trainer_form.html", {"form": form, "title": "Add Trainer"}
    )


@admin_required
def trainer_edit(request, pk):
    trainer = get_object_or_404(Trainer, pk=pk)
    form = TrainerForm(request.POST or None, instance=trainer)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Trainer updated.")
        return redirect("trainer_list")
    return render(
        request, "trainers/trainer_form.html", {"form": form, "title": "Edit Trainer"}
    )


@admin_required
def trainer_delete(request, pk):
    trainer = get_object_or_404(Trainer, pk=pk)
    if request.method == "POST":
        trainer.user.delete()
        messages.success(request, "Trainer deleted.")
        return redirect("trainer_list")
    return render(request, "trainers/trainer_confirm_delete.html", {"trainer": trainer})
