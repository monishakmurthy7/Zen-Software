from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import admin_required

from .forms import StudentForm
from .models import Student


@admin_required
def student_list(request):
    q = request.GET.get("q", "").strip()
    students = Student.objects.select_related("user").order_by("-id")
    if q:
        students = students.filter(
            Q(student_id__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(user__email__icontains=q)
            | Q(user__username__icontains=q)
        )
    return render(request, "students/student_list.html", {"students": students, "q": q})


@admin_required
def student_add(request):
    form = StudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student added.")
        return redirect("student_list")
    return render(
        request, "students/student_form.html", {"form": form, "title": "Add Student"}
    )


@admin_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student updated.")
        return redirect("student_list")
    return render(
        request, "students/student_form.html", {"form": form, "title": "Edit Student"}
    )


@admin_required
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        student.user.delete()
        messages.success(request, "Student deleted.")
        return redirect("student_list")
    return render(request, "students/student_confirm_delete.html", {"student": student})
