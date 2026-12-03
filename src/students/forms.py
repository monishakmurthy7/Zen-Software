from django import forms
from django.db import transaction

from accounts.models import User
from accounts.widgets import use_dmy_dates

from .models import Student


class StudentForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        help_text="Required for a new student. When editing, leave blank to keep the current password.",
    )

    class Meta:
        model = Student
        fields = ["joined_on", "date_of_birth", "address"]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
        }

    field_order = [
        "full_name", "email", "phone", "password",
        "joined_on", "date_of_birth", "address",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["email"].help_text = "The student uses this email to log in."
        self.fields["password"].widget.attrs["autocomplete"] = "new-password"
        if self.instance.pk:
            user = self.instance.user
            self.fields["full_name"].initial = user.get_full_name() or user.username
            self.fields["email"].initial = user.email
            self.fields["phone"].initial = user.phone
        use_dmy_dates(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email) | User.objects.filter(username__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("password"):
            self.add_error("password", "Password is required for a new student.")
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        data = self.cleaned_data
        is_new = not self.instance.pk
        user = User(role=User.Role.STUDENT) if is_new else self.instance.user

        first, _, last = data["full_name"].strip().partition(" ")
        user.first_name = first
        user.last_name = last.strip()
        user.email = data["email"]
        user.phone = data["phone"]
        user.username = data["email"]  # hidden login value, same as email
        if data.get("password"):
            user.set_password(data["password"])
        user.save()

        student = super().save(commit=False)
        student.user = user
        if commit:
            student.save()
        return student