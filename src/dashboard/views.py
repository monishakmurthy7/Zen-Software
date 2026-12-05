from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import render


@login_required
def home(request):
    user = request.user
    role = "admin" if user.is_superuser else user.role
    context = {}

    if role == "admin":
        from courses.models import Course
        from notifications.reminders import attendance_rows, payment_rows
        from projects.models import ProjectSubmission
        from students.models import Student
        from trainers.models import Trainer

        pay = payment_rows()
        fee = sum(r["fee"] for r in pay)
        paid = sum(r["paid"] for r in pay)
        att = [r for r in attendance_rows() if r["percent"] is not None]
        subs = ProjectSubmission.objects.count()
        approved = ProjectSubmission.objects.filter(status="approved").count()

        context["student_count"] = Student.objects.count()
        context["trainer_count"] = Trainer.objects.count()
        context["course_count"] = Course.objects.filter(is_active=True).count()
        context["pending_count"] = sum(1 for r in pay if r["due"] > 0)
        context["total_paid"] = paid
        context["total_due"] = sum(r["due"] for r in pay)
        context["paid_percent"] = round(paid * 100 / fee) if fee else 0
        context["avg_attendance"] = (
            round(sum(r["percent"] for r in att) / len(att)) if att else None
        )
        context["low_count"] = sum(1 for r in att if r["low"])
        context["project_percent"] = round(approved * 100 / subs) if subs else None
        context["project_approved"] = approved
        context["project_total"] = subs

    elif role == "trainer":
        from students.models import Student

        trainer = getattr(user, "trainer_profile", None)
        if trainer:
            batches = trainer.batches.select_related("course").annotate(
                student_total=Count("students")
            )
            context["trainer"] = trainer
            context["batches"] = batches
            context["batch_count"] = batches.count()
            context["ongoing_count"] = batches.filter(status="ongoing").count()
            context["student_count"] = (
                Student.objects.filter(batches__trainer=trainer).distinct().count()
            )

    else:
        student = getattr(user, "student_profile", None)
        if student:
            batches = student.batches.select_related("course", "trainer__user")
            records = student.attendance_records.all()
            total_days = records.count()
            attended = records.filter(status__in=["present", "late"]).count()
            total_fee = sum(b.course.fee for b in batches)
            paid = student.payments.aggregate(t=Sum("amount"))["t"] or 0
            context["student"] = student
            context["batches"] = batches
            context["attendance_percent"] = (
                round(attended * 100 / total_days) if total_days else None
            )
            context["pending_fee"] = max(total_fee - paid, 0)
            context["certificate_count"] = student.certificates.count()

    return render(request, f"{role}/dashboard.html", context)