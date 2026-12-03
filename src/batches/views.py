from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import admin_required

from .forms import BatchForm
from .models import Batch


@admin_required
def batch_list(request):
    q = request.GET.get("q", "").strip()
    batches = (
        Batch.objects.select_related("course", "trainer__user")
        .annotate(student_total=Count("students"))
        .order_by("-id")
    )
    if q:
        batches = batches.filter(
            Q(batch_code__icontains=q)
            | Q(name__icontains=q)
            | Q(course__title__icontains=q)
        )
    return render(request, "batches/batch_list.html", {"batches": batches, "q": q})


@admin_required
def batch_add(request):
    form = BatchForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Batch added.")
        return redirect("batch_list")
    return render(
        request, "batches/batch_form.html", {"form": form, "title": "Add Batch"}
    )


@admin_required
def batch_edit(request, pk):
    batch = get_object_or_404(Batch, pk=pk)
    form = BatchForm(request.POST or None, instance=batch)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Batch updated.")
        return redirect("batch_list")
    return render(
        request, "batches/batch_form.html", {"form": form, "title": "Edit Batch"}
    )


@admin_required
def batch_delete(request, pk):
    batch = get_object_or_404(Batch, pk=pk)
    if request.method == "POST":
        batch.delete()
        messages.success(request, "Batch deleted.")
        return redirect("batch_list")
    return render(request, "batches/batch_confirm_delete.html", {"batch": batch})
