import os

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone

from accounts.decorators import get_role
from batches.models import Batch

from .models import Assignment, Submission

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".txt", ".zip", ".png", ".jpg", ".jpeg",
    ".py", ".ipynb", ".ppt", ".pptx", ".xlsx", ".csv", ".html", ".css", ".js",
}
MAX_UPLOAD_MB = 10


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ["batch", "title", "description", "due_date", "max_marks"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        batches = Batch.objects.select_related("course")
        if user is not None and get_role(user) == "trainer":
            batches = batches.filter(trainer__user=user)
        self.fields["batch"].queryset = batches
        self.fields["batch"].label_from_instance = lambda b: f"{b.batch_code} - {b.name} ({b.course.title})"
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)

    def clean_max_marks(self):
        marks = self.cleaned_data["max_marks"]
        if marks < 1:
            raise forms.ValidationError("Maximum marks must be at least 1.")
        return marks


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["file", "notes"]
        labels = {"file": "Your file", "notes": "Notes for the trainer (optional)"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_file(self):
        f = self.cleaned_data["file"]
        if isinstance(f, UploadedFile):
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                raise forms.ValidationError("This file type is not allowed. Use PDF, DOCX, ZIP, image, code files and similar.")
            if f.size > MAX_UPLOAD_MB * 1024 * 1024:
                raise forms.ValidationError(f"File is too big. Maximum is {MAX_UPLOAD_MB} MB.")
        return f


class GradeForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["marks", "feedback"]
        widgets = {"feedback": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["marks"].required = True
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_marks(self):
        marks = self.cleaned_data["marks"]
        maximum = self.instance.assignment.max_marks
        if marks is not None and marks > maximum:
            raise forms.ValidationError(f"Marks cannot be more than {maximum}.")
        return marks

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.graded_on = timezone.now()
        if commit:
            obj.save()
        return obj