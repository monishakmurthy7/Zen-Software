from decimal import Decimal

from django.shortcuts import render

from accounts.decorators import admin_required
from batches.models import Batch
from courses.models import Course
from students.models import Student
from trainers.models import Trainer

from .reminders import LOW_ATTENDANCE, attendance_rows, payment_rows


@admin_required
def reports(request):
    attendance = attendance_rows()
    payments = payment_rows()

    with_records = [r for r in attendance if r["percent"] is not None]
    average = None
    if with_records:
        average = round(sum(r["percent"] for r in with_records) / len(with_records))

    zero = Decimal("0")
    context = {
        "students": Student.objects.count(),
        "trainers": Trainer.objects.count(),
        "courses": Course.objects.count(),
        "batches": Batch.objects.count(),
        "average": average,
        "limit": LOW_ATTENDANCE,
        "low_rows": [r for r in attendance if r["low"]],
        "total_fee": sum((r["fee"] for r in payments), zero),
        "total_paid": sum((r["paid"] for r in payments), zero),
        "total_due": sum((r["due"] for r in payments), zero),
        "due_rows": sorted(
            (r for r in payments if r["due"] > 0),
            key=lambda r: r["due"],
            reverse=True,
        )[:10],
    }
    return render(request, "notifications/reports.html", context)
