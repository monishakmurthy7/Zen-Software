from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import get_role, staff_required, student_required

from .forms import AssignmentForm, GradeForm, SubmissionForm
from .models import Assignment, Submission


def _assignments_for(user):
    """Assignments this person is allowed to see."""
    role = get_role(user)
    qs = Assignment.objects.select_related("batch__course")
    if role == "admin":
            return qs.none()
    if role == "trainer":
            return qs.filter(batch__trainer__user=user)
    return qs.filter(batch__students__user=user)


@login_required
def assignment_list(request):
    assignments = _assignments_for(request.user)

    if get_role(request.user) == "student":
        assignments = list(assignments)
        student = getattr(request.user, "student_profile", None)
        subs = {}
        if student:
            subs = {
                s.assignment_id: s
                for s in Submission.objects.filter(student=student, assignment__in=assignments)
            }
        rows = [{"a": a, "sub": subs.get(a.pk)} for a in assignments]
        return render(request, "assignments/assignment_list.html", {"is_student": True, "rows": rows})

    assignments = assignments.annotate(
        submitted=Count("submissions", distinct=True),
        graded=Count("submissions", filter=Q(submissions__marks__isnull=False), distinct=True),
        class_size=Count("batch__students", distinct=True),
    )
    return render(request, "assignments/assignment_list.html", {"is_student": False, "assignments": assignments})


@staff_required
def assignment_add(request):
    form = AssignmentForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Assignment posted.")
        return redirect("assignment_list")
    return render(request, "assignments/assignment_form.html", {"form": form, "title": "New Assignment"})


@staff_required
def assignment_edit(request, pk):
    assignment = get_object_or_404(_assignments_for(request.user), pk=pk)
    form = AssignmentForm(request.POST or None, instance=assignment, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Assignment updated.")
        return redirect("assignment_list")
    return render(request, "assignments/assignment_form.html", {"form": form, "title": "Edit Assignment"})


@staff_required
def assignment_delete(request, pk):
    assignment = get_object_or_404(_assignments_for(request.user), pk=pk)
    if request.method == "POST":
        assignment.delete()
        messages.success(request, "Assignment deleted.")
        return redirect("assignment_list")
    return render(request, "assignments/assignment_confirm_delete.html", {"assignment": assignment})


@staff_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(_assignments_for(request.user), pk=pk)
    subs = {s.student_id: s for s in assignment.submissions.all()}
    students = assignment.batch.students.select_related("user").order_by("student_id")
    rows = [{"student": s, "sub": subs.get(s.pk)} for s in students]
    submitted = sum(1 for r in rows if r["sub"])
    return render(request, "assignments/assignment_detail.html", {
        "assignment": assignment, "rows": rows, "submitted": submitted,
    })


@student_required
def assignment_submit(request, pk):
    assignment = get_object_or_404(_assignments_for(request.user), pk=pk)
    student = getattr(request.user, "student_profile", None)
    if student is None:
        raise PermissionDenied

    submission = Submission.objects.filter(assignment=assignment, student=student).first()
    locked = submission is not None and submission.is_graded
    form = None

    if not locked:
        instance = submission or Submission(assignment=assignment, student=student)
        form = SubmissionForm(request.POST or None, request.FILES or None, instance=instance)
        if request.method == "POST" and form.is_valid():
            sub = form.save(commit=False)
            sub.submitted_on = timezone.now()
            sub.save()
            messages.success(request, "Your work was submitted.")
            return redirect("assignment_submit", pk=assignment.pk)

    return render(request, "assignments/assignment_submit.html", {
        "assignment": assignment, "submission": submission, "form": form,
    })


@staff_required
def submission_grade(request, pk):
    submission = get_object_or_404(
        Submission.objects.select_related("assignment__batch", "student__user"),
        pk=pk,
        assignment__in=_assignments_for(request.user),
    )
    form = GradeForm(request.POST or None, instance=submission)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Marks saved.")
        return redirect("assignment_detail", pk=submission.assignment_id)
    return render(request, "assignments/submission_grade.html", {"form": form, "submission": submission})


@login_required
def submission_file(request, pk):
    submission = get_object_or_404(Submission.objects.select_related("student"), pk=pk)
    user = request.user

    if get_role(user) == "student":
        allowed = submission.student.user_id == user.pk
    else:
        allowed = _assignments_for(user).filter(pk=submission.assignment_id).exists()
    if not allowed:
        raise PermissionDenied

    try:
        handle = submission.file.open("rb")
    except FileNotFoundError:
        raise Http404("The file is missing on the server.")
    return FileResponse(handle, as_attachment=True, filename=submission.filename)