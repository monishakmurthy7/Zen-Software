from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import admin_required

from .forms import CourseForm
from .models import Course


@admin_required
def course_list(request):
    q = request.GET.get("q", "").strip()
    courses = Course.objects.order_by("-id")
    for term in q.split():
        courses = courses.filter(
            Q(course_code__icontains=term) | Q(title__icontains=term)
        )
    return render(request, "courses/course_list.html", {"courses": courses, "q": q})


@admin_required
def course_add(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Course added.")
        return redirect("course_list")
    return render(
        request, "courses/course_form.html", {"form": form, "title": "Add Course"}
    )


@admin_required
def course_edit(request, pk):
    course = get_object_or_404(Course, pk=pk)
    form = CourseForm(request.POST or None, instance=course)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Course updated.")
        return redirect("course_list")
    return render(
        request, "courses/course_form.html", {"form": form, "title": "Edit Course"}
    )


@admin_required
@admin_required
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == "POST":
        try:
            course.delete()
            messages.success(request, "Course deleted.")
        except ProtectedError:
            messages.error(
                request,
                "This course has batches. Delete or change those batches first.",
            )
        return redirect("course_list")
    return render(request, "courses/course_confirm_delete.html", {"course": course})
