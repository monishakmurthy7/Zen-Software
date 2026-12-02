from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home(request):
    role = "admin" if request.user.is_superuser else request.user.role
    context = {}
    if role == "admin":
        from students.models import Student
        context["student_count"] = Student.objects.count()
    return render(request, f"{role}/dashboard.html", context)