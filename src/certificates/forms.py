from django import forms

from .models import Certificate


class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = ["student", "batch", "issued_on"]
        labels = {"issued_on": "Issue date"}
        widgets = {
            "issued_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = self.fields[
            "student"
        ].queryset.select_related("user")
        self.fields["student"].label_from_instance = (
            lambda s: f"{s.student_id} - {s.user.get_full_name() or s.user.username}"
        )
        self.fields["batch"].queryset = self.fields["batch"].queryset.select_related(
            "course"
        )
        self.fields["batch"].label_from_instance = (
            lambda b: f"{b.batch_code} - {b.name} ({b.course.title})"
        )
        for field in self.fields.values():
            css = (
                "form-select"
                if isinstance(field.widget, forms.Select)
                else "form-control"
            )
            field.widget.attrs.setdefault("class", css)

    def clean(self):
        cleaned = super().clean()
        student, batch = cleaned.get("student"), cleaned.get("batch")
        if student and batch and not batch.students.filter(pk=student.pk).exists():
            self.add_error("student", "This student is not in the selected batch.")
        return cleaned
