from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import admin_required

from .forms import PaymentForm
from .models import Payment
from .utils import get_dues


@admin_required
def payment_list(request):
    q = request.GET.get("q", "").strip()
    payments = Payment.objects.select_related("student__user")
    if q:
        payments = payments.filter(
            Q(receipt_no__icontains=q)
            | Q(student__student_id__icontains=q)
            | Q(student__user__first_name__icontains=q)
            | Q(student__user__last_name__icontains=q)
            | Q(student__user__username__icontains=q)
        )
    return render(request, "payments/payment_list.html", {"payments": payments, "q": q})


@admin_required
def payment_add(request):
    form = PaymentForm(
        request.POST or None,
        initial={
            "student": request.GET.get("student"),
            "paid_on": timezone.localdate(),
        },
    )
    if request.method == "POST" and form.is_valid():
        payment = form.save()
        messages.success(request, f"Payment recorded. Receipt {payment.receipt_no}.")
        return redirect("payment_list")
    return render(
        request, "payments/payment_form.html", {"form": form, "title": "Record Payment"}
    )


@admin_required
def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == "POST":
        payment.delete()
        messages.success(request, "Payment deleted.")
        return redirect("payment_list")
    return render(request, "payments/payment_confirm_delete.html", {"payment": payment})


@login_required
def payment_receipt(request, pk):
    payment = get_object_or_404(Payment.objects.select_related("student__user"), pk=pk)
    user = request.user
    is_admin = user.is_superuser or getattr(user, "role", "") == "admin"
    is_owner = payment.student.user_id == user.pk
    if not (is_admin or is_owner):
        raise PermissionDenied
    return render(request, "payments/payment_receipt.html", {"payment": payment})


@admin_required
def payment_dues(request):
    rows = get_dues()
    only_pending = request.GET.get("filter") == "pending"
    if only_pending:
        rows = [r for r in rows if r["pending"] > 0]
    totals = {
        "total": sum(r["total"] for r in rows),
        "paid": sum(r["paid"] for r in rows),
        "pending": sum(r["pending"] for r in rows if r["pending"] > 0),
    }
    return render(
        request,
        "payments/payment_dues.html",
        {
            "rows": rows,
            "totals": totals,
            "only_pending": only_pending,
        },
    )
