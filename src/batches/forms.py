from django import forms

from .models import Batch


class BatchForm(forms.ModelForm):
    class Meta:
        model = Batch
        fields = [
            "name",
            "course",
            "trainer",
            "students",
            "start_date",
            "end_date",
            "timing",
            "capacity",
            "status",
        ]
        labels = {"students": "Students in this batch"}
        help_texts = {
            "students": "Hold Ctrl (or Cmd) and click to select several students.",
            "timing": "For example: 10:00 AM - 12:00 PM",
        }
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "students": forms.SelectMultiple(attrs={"size": 8}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["trainer"].label_from_instance = (
            lambda t: f"{t.trainer_id} - {t.user.get_full_name() or t.user.username}"
        )
        self.fields["students"].label_from_instance = (
            lambda s: f"{s.student_id} - {s.user.get_full_name() or s.user.username}"
        )
        self.fields["trainer"].queryset = self.fields[
            "trainer"
        ].queryset.select_related("user")
        self.fields["students"].queryset = self.fields[
            "students"
        ].queryset.select_related("user")
        for field in self.fields.values():
            css = (
                "form-select"
                if isinstance(field.widget, forms.Select)
                else "form-control"
            )
            field.widget.attrs.setdefault("class", css)

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be before the start date.")
        students, capacity = cleaned.get("students"), cleaned.get("capacity")
        if students is not None and capacity and students.count() > capacity:
            self.add_error(
                "students",
                f"You selected {students.count()} students but capacity is {capacity}.",
            )
        return cleaned
