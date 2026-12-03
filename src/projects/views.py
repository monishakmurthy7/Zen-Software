from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ProjectForm, ReviewForm, SubmissionForm
from .models import Project, ProjectSubmission


def get_role(user):
    return "admin" if user.is_superuser else user.role


def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if get_role(request.user) not in ("admin", "trainer"):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return login_required(wrapper)


def visible_projects(user):
    qs = Project.objects.select_related("batch", "batch__course")
    role = get_role(user)
    if role == "admin":
        return qs
    if role == "trainer":
        return qs.filter(batch__trainer__user=user)
    return qs.filter(batch__students__user=user).distinct()


@login_required
def project_list(request):
    role = get_role(request.user)
    qs = visible_projects(request.user)
    if role == "student":
        projects = list(qs)
        student = getattr(request.user, "student_profile", None)
        mine = {}
        if student:
            mine = {s.project_id: s for s in student.project_submissions.all()}
        for p in projects:
            p.my_submission = mine.get(p.pk)
    else:
        projects = qs.annotate(
            sub_count=Count("submissions", distinct=True),
            approved_count=Count(
                "submissions", filter=Q(submissions__status="approved"), distinct=True
            ),
        )
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": projects,
            "role": role,
            "today": timezone.localdate(),
        },
    )


@staff_required
def project_create(request):
    form = ProjectForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.save()
        messages.success(request, "Project posted.")
        return redirect("project_list")
    return render(
        request, "projects/project_form.html", {"form": form, "title": "Post project"}
    )


@staff_required
def project_edit(request, pk):
    project = get_object_or_404(visible_projects(request.user), pk=pk)
    form = ProjectForm(request.POST or None, instance=project, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Project updated.")
        return redirect("project_detail", pk=pk)
    return render(
        request, "projects/project_form.html", {"form": form, "title": "Edit project"}
    )


@staff_required
def project_delete(request, pk):
    project = get_object_or_404(visible_projects(request.user), pk=pk)
    if request.method == "POST":
        project.delete()
        messages.success(request, "Project deleted.")
        return redirect("project_list")
    return render(request, "projects/project_confirm_delete.html", {"project": project})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(visible_projects(request.user), pk=pk)
    role = get_role(request.user)
    context = {"project": project, "role": role, "today": timezone.localdate()}

    if role in ("admin", "trainer"):
        subs = {s.student_id: s for s in project.submissions.all()}
        students = project.batch.students.select_related("user")
        context["rows"] = [
            {"student": st, "submission": subs.get(st.pk)} for st in students
        ]
        context["submitted_count"] = len(subs)
        return render(request, "projects/project_detail.html", context)

    student = getattr(request.user, "student_profile", None)
    if student is None:
        raise PermissionDenied
    submission = ProjectSubmission.objects.filter(
        project=project, student=student
    ).first()
    locked = bool(submission and submission.status == ProjectSubmission.Status.APPROVED)
    form = None
    if not locked:
        form = SubmissionForm(
            request.POST or None, request.FILES or None, instance=submission
        )
        if request.method == "POST" and form.is_valid():
            obj = form.save(commit=False)
            obj.project = project
            obj.student = student
            obj.status = ProjectSubmission.Status.SUBMITTED
            obj.save()
            messages.success(request, "Your project was submitted.")
            return redirect("project_detail", pk=pk)
    context.update({"submission": submission, "form": form, "locked": locked})
    return render(request, "projects/project_detail.html", context)


@staff_required
def project_review(request, pk):
    submission = get_object_or_404(
        ProjectSubmission.objects.select_related("project", "student__user"), pk=pk
    )
    if not visible_projects(request.user).filter(pk=submission.project_id).exists():
        raise PermissionDenied
    form = ReviewForm(request.POST or None, instance=submission)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Review saved.")
        return redirect("project_detail", pk=submission.project_id)
    return render(
        request,
        "projects/project_review.html",
        {"form": form, "submission": submission},
    )
