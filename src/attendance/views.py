from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.decorators import admin_required
from batches.models import Batch

from .models import Attendance


def _get_batch(value):
    if value and str(value).isdigit():
        return Batch.objects.select_related("course").filter(pk=int(value)).first()
    return None


def _get_date(value):
    try:
        return parse_date(value) if value else None
    except ValueError:
        return None


@admin_required
def attendance_mark(request):
    data = request.POST if request.method == "POST" else request.GET
    batch = _get_batch(data.get("batch"))
    today = timezone.localdate()
    day = _get_date(data.get("date")) or today
    rows = []

    if batch:
        students = list(batch.students.select_related("user").order_by("student_id"))

        if request.method == "POST":
            if day > today:
                messages.error(request, "You cannot mark attendance for a future date.")
            else:
                valid = {choice[0] for choice in Attendance.Status.choices}
                for s in students:
                    status = request.POST.get(f"status_{s.pk}")
                    if status in valid:
                        Attendance.objects.update_or_create(
                            batch=batch,
                            student=s,
                            date=day,
                            defaults={"status": status},
                        )
                messages.success(request, "Attendance saved.")
                return redirect(
                    f"{reverse('attendance_mark')}?batch={batch.pk}&date={day.isoformat()}"
                )

        existing = dict(
            Attendance.objects.filter(batch=batch, date=day).values_list(
                "student_id", "status"
            )
        )
        rows = [
            {"student": s, "status": existing.get(s.pk, "present")} for s in students
        ]

    return render(
        request,
        "attendance/attendance_mark.html",
        {
            "batches": Batch.objects.order_by("-id"),
            "batch": batch,
            "day": day,
            "today": today,
            "rows": rows,
        },
    )


@admin_required
def attendance_report(request):
    batch = _get_batch(request.GET.get("batch"))
    rows = []
    classes_held = 0

    if batch:
        classes_held = (
            Attendance.objects.filter(batch=batch).values("date").distinct().count()
        )
        attended_states = [Attendance.Status.PRESENT, Attendance.Status.LATE]
        students = (
            batch.students.select_related("user")
            .annotate(
                total=Count(
                    "attendance_records", filter=Q(attendance_records__batch=batch)
                ),
                attended=Count(
                    "attendance_records",
                    filter=Q(
                        attendance_records__batch=batch,
                        attendance_records__status__in=attended_states,
                    ),
                ),
            )
            .order_by("student_id")
        )
        for s in students:
            s.percent = round(s.attended * 100 / s.total) if s.total else None
            rows.append(s)

    return render(
        request,
        "attendance/attendance_report.html",
        {
            "batches": Batch.objects.order_by("-id"),
            "batch": batch,
            "rows": rows,
            "classes_held": classes_held,
        },
    )
