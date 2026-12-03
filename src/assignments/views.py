from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import AssignmentForm, GradeForm, SubmissionForm
from .models import Assignment, Submission


def get_role(user):
    return "admin" if user.is_superuser else user.role


def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if get_role(request.user) not in ("admin", "trainer"):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return login_required(wrapper)


def visible_assignments(user):
    qs = Assignment.objects.select_related("batch", "batch__course")
    role = get_role(user)
    if role == "admin":
        return qs
    if role == "trainer":
        return qs.filter(batch__trainer__user=user)
    return qs.filter(batch__students__user=user).distinct()


@login_required
def assignment_list(request):
    role = get_role(request.user)
    qs = visible_assignments(request.user)
    if role == "student":
        assignments = list(qs)
        student = getattr(request.user, "student_profile", None)
        mine = {}
        if student:
            mine = {s.assignment_id: s for s in student.submissions.all()}
        for a in assignments:
            a.my_submission = mine.get(a.pk)
    else:
        assignments = qs.annotate(sub_count=Count("submissions", distinct=True))
    return render(
        request,
        "assignments/assignment_list.html",
        {
            "assignments": assignments,
            "role": role,
            "today": timezone.localdate(),
        },
    )


@staff_required
def assignment_create(request):
    form = AssignmentForm(
        request.POST or None, request.FILES or None, user=request.user
    )
    if request.method == "POST" and form.is_valid():
        assignment = form.save(commit=False)
        assignment.created_by = request.user
        assignment.save()
        messages.success(request, "Assignment posted.")
        return redirect("assignment_list")
    return render(
        request,
        "assignments/assignment_form.html",
        {"form": form, "title": "Post assignment"},
    )


@staff_required
def assignment_edit(request, pk):
    assignment = get_object_or_404(visible_assignments(request.user), pk=pk)
    form = AssignmentForm(
        request.POST or None,
        request.FILES or None,
        instance=assignment,
        user=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Assignment updated.")
        return redirect("assignment_detail", pk=pk)
    return render(
        request,
        "assignments/assignment_form.html",
        {"form": form, "title": "Edit assignment"},
    )


@staff_required
def assignment_delete(request, pk):
    assignment = get_object_or_404(visible_assignments(request.user), pk=pk)
    if request.method == "POST":
        assignment.delete()
        messages.success(request, "Assignment deleted.")
        return redirect("assignment_list")
    return render(
        request,
        "assignments/assignment_confirm_delete.html",
        {"assignment": assignment},
    )


@login_required
def assignment_detail(request, pk):
    assignment = get_object_or_404(visible_assignments(request.user), pk=pk)
    role = get_role(request.user)
    context = {"assignment": assignment, "role": role, "today": timezone.localdate()}

    if role in ("admin", "trainer"):
        subs = {s.student_id: s for s in assignment.submissions.all()}
        students = assignment.batch.students.select_related("user")
        context["rows"] = [
            {"student": st, "submission": subs.get(st.pk)} for st in students
        ]
        context["submitted_count"] = len(subs)
        return render(request, "assignments/assignment_detail.html", context)

    student = getattr(request.user, "student_profile", None)
    if student is None:
        raise PermissionDenied
    submission = Submission.objects.filter(
        assignment=assignment, student=student
    ).first()
    locked = bool(submission and submission.is_graded)
    form = None
    if not locked:
        form = SubmissionForm(
            request.POST or None, request.FILES or None, instance=submission
        )
        if request.method == "POST" and form.is_valid():
            obj = form.save(commit=False)
            obj.assignment = assignment
            obj.student = student
            obj.save()
            messages.success(request, "Your work was submitted.")
            return redirect("assignment_detail", pk=pk)
    context.update({"submission": submission, "form": form, "locked": locked})
    return render(request, "assignments/assignment_detail.html", context)


@staff_required
def grade_submission(request, pk):
    submission = get_object_or_404(
        Submission.objects.select_related("assignment", "student__user"), pk=pk
    )
    if (
        not visible_assignments(request.user)
        .filter(pk=submission.assignment_id)
        .exists()
    ):
        raise PermissionDenied
    form = GradeForm(request.POST or None, instance=submission)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Marks saved.")
        return redirect("assignment_detail", pk=submission.assignment_id)
    return render(
        request, "assignments/grade_form.html", {"form": form, "submission": submission}
    )
