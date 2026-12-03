from django import forms

from batches.models import Batch

from .models import Assignment, Submission


def style(form):
    for field in form.fields.values():
        css = (
            "form-select" if isinstance(field.widget, forms.Select) else "form-control"
        )
        field.widget.attrs.setdefault("class", css)


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = [
            "batch",
            "title",
            "description",
            "attachment",
            "due_date",
            "max_marks",
        ]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_superuser:
            self.fields["batch"].queryset = Batch.objects.filter(trainer__user=user)
        style(self)


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["file", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class GradeForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ["marks", "feedback"]
        widgets = {"feedback": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["marks"].required = True
        style(self)

    def clean_marks(self):
        marks = self.cleaned_data["marks"]
        maximum = self.instance.assignment.max_marks
        if marks > maximum:
            raise forms.ValidationError(f"Marks cannot be more than {maximum}.")
        return marks
