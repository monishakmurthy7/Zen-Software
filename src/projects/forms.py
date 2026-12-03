from django import forms

from accounts.widgets import use_dmy_dates
from batches.models import Batch

from .models import Project, ProjectSubmission


def style(form):
    for field in form.fields.values():
        css = (
            "form-select" if isinstance(field.widget, forms.Select) else "form-control"
        )
        field.widget.attrs.setdefault("class", css)


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["batch", "title", "description", "deadline"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_superuser:
            self.fields["batch"].queryset = Batch.objects.filter(trainer__user=user)
        style(self)
        use_dmy_dates(self)


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = ProjectSubmission
        fields = ["repo_url", "file", "note"]
        labels = {
            "repo_url": "GitHub / project link",
            "file": "Project file (ZIP etc.)",
        }
        widgets = {"note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("repo_url") and not cleaned.get("file"):
            raise forms.ValidationError("Add a project link, a file, or both.")
        return cleaned


class ReviewForm(forms.ModelForm):
    status = forms.ChoiceField(
        choices=[("approved", "Approved"), ("changes_requested", "Needs changes")]
    )

    class Meta:
        model = ProjectSubmission
        fields = ["status", "feedback"]
        widgets = {"feedback": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("status") == "changes_requested"
            and not cleaned.get("feedback", "").strip()
        ):
            self.add_error("feedback", "Tell the student what to change.")
        return cleaned
