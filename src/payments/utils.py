from django.db.models import Sum

from students.models import Student

from .models import Payment


def get_dues():
    paid_map = dict(
        Payment.objects.order_by()
        .values_list("student_id")
        .annotate(total=Sum("amount"))
    )
    students = Student.objects.select_related("user").prefetch_related(
        "batches__course"
    )
    rows = []
    for s in students:
        total = sum(b.course.fee for b in s.batches.all())
        paid = paid_map.get(s.pk, 0)
        rows.append(
            {
                "student": s,
                "total": total,
                "paid": paid,
                "pending": total - paid,
            }
        )
    return rows
