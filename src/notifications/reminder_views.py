from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.decorators import admin_required

from .reminders import (
    LOW_ATTENDANCE,
    attendance_rows,
    payment_rows,
    send_attendance_reminders,
    send_payment_reminders,
)


@admin_required
def attendance_overview(request):
    if request.method == "POST":
        sent = send_attendance_reminders(request.POST.get("student"), True)
        messages.success(request, f"{sent} reminder(s) sent.")
        return redirect("attendance_overview")
    return render(
        request,
        "notifications/attendance_overview.html",
        {"rows": attendance_rows(), "limit": LOW_ATTENDANCE},
    )


@admin_required
def payment_dues(request):
    if request.method == "POST":
        sent = send_payment_reminders(request.POST.get("student"), True)
        messages.success(request, f"{sent} reminder(s) sent.")
        return redirect("dues_reminders")
    return render(
        request,
        "notifications/payment_dues.html",
        {"rows": payment_rows()},
    )


