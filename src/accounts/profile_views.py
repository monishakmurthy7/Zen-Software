from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .profile_forms import ProfileForm, StyledPasswordChangeForm


@login_required
def profile(request):
    user = request.user
    student = getattr(user, "student_profile", None)
    trainer = getattr(user, "trainer_profile", None)
    batches = []
    if student:
        batches = student.batches.select_related("course")
    elif trainer:
        batches = trainer.batches.select_related("course")
    return render(
        request,
        "accounts/profile.html",
        {
            "student": student,
            "trainer": trainer,
            "batches": batches,
            "role_label": (
                "Administrator" if user.is_superuser else user.get_role_display()
            ),
        },
    )


@login_required
def profile_edit(request):
    form = ProfileForm(
        request.POST or None, request.FILES or None, instance=request.user
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "accounts/profile_edit.html", {"form": form})


@login_required
def password_change(request):
    form = StyledPasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)  # keeps you logged in
        messages.success(request, "Password changed.")
        return redirect("profile")
    return render(request, "accounts/password_change.html", {"form": form})
