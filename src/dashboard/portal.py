from datetime import date
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from attendance.models import Attendance


def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if user.is_superuser or user.role != role:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator


def get_student(request):
    student = getattr(request.user, "student_profile", None)
    if student is None:
        raise PermissionDenied
    return student


def get_trainer(request):
    trainer = getattr(request.user, "trainer_profile", None)
    if trainer is None:
        raise PermissionDenied
    return trainer


def percent(attended, total):
    return round(attended * 100 / total) if total else None


# ---------- STUDENT ----------


@role_required("student")
def my_courses(request):
    student = get_student(request)
    batches = student.batches.select_related("course", "trainer__user")
    return render(request, "portal/my_courses.html", {"batches": batches})


@role_required("student")
def my_attendance(request):
    student = get_student(request)
    records = list(student.attendance_records.select_related("batch"))
    summary = []
    for b in student.batches.all():
        mine = [r for r in records if r.batch_id == b.pk]
        attended = sum(1 for r in mine if r.status in ("present", "late"))
        summary.append(
            {
                "batch": b,
                "total": len(mine),
                "attended": attended,
                "percent": percent(attended, len(mine)),
            }
        )
    return render(
        request,
        "portal/my_attendance.html",
        {
            "summary": summary,
            "records": records[:60],
        },
    )


@role_required("student")
def my_payments(request):
    student = get_student(request)
    payments = student.payments.all()
    batches = student.batches.select_related("course")
    total_fee = sum(b.course.fee for b in batches)
    paid = payments.aggregate(t=Sum("amount"))["t"] or 0
    return render(
        request,
        "portal/my_payments.html",
        {
            "payments": payments,
            "total_fee": total_fee,
            "paid": paid,
            "pending": max(total_fee - paid, 0),
        },
    )


@role_required("student")
def my_certificates(request):
    student = get_student(request)
    issued = {c.batch_id: c for c in student.certificates.all()}
    rows = [
        {"batch": b, "certificate": issued.get(b.pk)}
        for b in student.batches.select_related("course")
    ]
    return render(request, "portal/my_certificates.html", {"rows": rows})


# ---------- TRAINER ----------


@role_required("trainer")
def trainer_batches(request):
    trainer = get_trainer(request)
    batches = trainer.batches.select_related("course").annotate(
        student_total=Count("students")
    )
    return render(request, "portal/trainer_batches.html", {"batches": batches})


@role_required("trainer")
def trainer_batch_detail(request, pk):
    trainer = get_trainer(request)
    batch = get_object_or_404(trainer.batches.select_related("course"), pk=pk)
    records = list(Attendance.objects.filter(batch=batch))
    rows = []
    for s in batch.students.select_related("user"):
        mine = [r for r in records if r.student_id == s.pk]
        attended = sum(1 for r in mine if r.status in ("present", "late"))
        rows.append(
            {"student": s, "total": len(mine), "percent": percent(attended, len(mine))}
        )
    return render(
        request, "portal/trainer_batch_detail.html", {"batch": batch, "rows": rows}
    )


@role_required("trainer")
def trainer_attendance(request):
    trainer = get_trainer(request)
    batches = trainer.batches.all()
    today = timezone.localdate()

    try:
        day = date.fromisoformat(request.GET.get("date") or "")
    except ValueError:
        day = today
    if day > today:
        day = today

    batch = None
    batch_id = request.GET.get("batch", "")
    if batch_id.isdigit():
        batch = batches.filter(pk=int(batch_id)).first()

    students = []
    if batch:
        students = list(batch.students.select_related("user"))
        existing = {
            a.student_id: a.status
            for a in Attendance.objects.filter(batch=batch, date=day)
        }
        for s in students:
            s.current = existing.get(s.pk, "present")

        if request.method == "POST":
            valid = {"present", "late", "absent"}
            for s in students:
                status = request.POST.get(f"status_{s.pk}")
                if status in valid:
                    Attendance.objects.update_or_create(
                        batch=batch, student=s, date=day, defaults={"status": status}
                    )
            messages.success(request, "Attendance saved.")
            url = reverse("trainer_attendance")
            return redirect(f"{url}?batch={batch.pk}&date={day.isoformat()}")

    return render(
        request,
        "portal/trainer_attendance.html",
        {
            "batches": batches,
            "batch": batch,
            "students": students,
            "day": day,
            "today": today,
        },
    )
