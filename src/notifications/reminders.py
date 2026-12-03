"""Attendance and payment reminders, sent as in-app notifications."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from students.models import Student

from .models import Notification

LOW_ATTENDANCE = 60
REPEAT_AFTER_DAYS = 7


def attendance_rows():
    """One row per student with their attendance percentage out of 100."""
    students = (
        Student.objects.select_related("user")
        .annotate(
            total=Count("attendance_records", distinct=True),
            attended=Count(
                "attendance_records",
                filter=Q(attendance_records__status__in=["present", "late"]),
                distinct=True,
            ),
        )
        .order_by("student_id")
    )
    rows = []
    for student in students:
        percent = None
        if student.total:
            percent = round(student.attended * 100 / student.total)
        rows.append(
            {
                "student": student,
                "total": student.total,
                "attended": student.attended,
                "percent": percent,
                "low": percent is not None and percent < LOW_ATTENDANCE,
            }
        )
    return rows


def payment_rows():
    """One row per student: course fees, amount paid and amount due."""
    students = Student.objects.select_related("user").prefetch_related(
        "batches__course", "payments"
    )
    rows = []
    for student in students.order_by("student_id"):
        fees = {b.course_id: b.course.fee for b in student.batches.all()}
        fee = sum(fees.values(), Decimal("0"))
        paid = sum((p.amount for p in student.payments.all()), Decimal("0"))
        rows.append(
            {
                "student": student,
                "fee": fee,
                "paid": paid,
                "due": max(fee - paid, Decimal("0")),
            }
        )
    return rows


def _remind(user, prefix, message, link, force):
    """Create a notification, skipping repeats from the last few days."""
    if not force:
        since = timezone.now() - timedelta(days=REPEAT_AFTER_DAYS)
        if Notification.objects.filter(
            user=user, message__startswith=prefix, created_at__gte=since
        ).exists():
            return False
    Notification.objects.create(user=user, message=message, link=link)
    return True


def send_attendance_reminders(student_pk=None, force=False):
    sent = 0
    for row in attendance_rows():
        student = row["student"]
        if not row["low"]:
            continue
        if student_pk and str(student.pk) != str(student_pk):
            continue
        message = (
            f"Your attendance is low ({row['percent']}%). "
            f"Please attend regularly, {LOW_ATTENDANCE}% is the minimum."
        )
        if _remind(
            student.user,
            "Your attendance is low",
            message,
            reverse("my_attendance"),
            force,
        ):
            sent += 1
    return sent


def send_payment_reminders(student_pk=None, force=False):
    sent = 0
    for row in payment_rows():
        student = row["student"]
        if row["due"] <= 0:
            continue
        if student_pk and str(student.pk) != str(student_pk):
            continue
        message = f"Payment due: Rs. {row['due']:.2f} is still pending."
        if _remind(
            student.user,
            "Payment due",
            message,
            reverse("my_payments"),
            force,
        ):
            sent += 1
    return sent
