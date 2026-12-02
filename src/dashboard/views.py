from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    role = "admin" if request.user.is_superuser else request.user.role
    context = {}
    if role == "admin":
        from courses.models import Course
        from students.models import Student
        from trainers.models import Trainer
        context["student_count"] = Student.objects.count()
        context["trainer_count"] = Trainer.objects.count()
        context["course_count"] = Course.objects.filter(is_active=True).count()
    return render(request, f"{role}/dashboard.html", context)