from django.shortcuts import render

from batches.models import Batch
from certificates.models import Certificate
from courses.models import Course
from students.models import Student
from trainers.models import Trainer


def landing(request):
    active = Course.objects.filter(is_active=True)
    context = {
        "students": Student.objects.count(),
        "trainers": Trainer.objects.count(),
        "courses": active.count(),
        "certificates": Certificate.objects.count(),
        "upcoming": Batch.objects.filter(status=Batch.Status.UPCOMING).count(),
        "featured_courses": active.order_by("title")[:6],
    }
    return render(request, "landing.html", context)