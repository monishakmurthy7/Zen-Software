from django import forms
from django.db import transaction

from accounts.models import User

from .models import Trainer


class TrainerForm(forms.ModelForm):
    username = forms.CharField(max_length=150)
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        help_text="Required for a new trainer. When editing, leave blank to keep the current password.",
    )

    class Meta:
        model = Trainer
        fields = ["specialization", "experience_years"]
        labels = {"specialization": "Specializations"}
        widgets = {
            "specialization": forms.TextInput(
                attrs={"placeholder": "e.g. Python, Django, SQL"}
            ),
        }
        help_texts = {"specialization": "Separate multiple skills with commas."}

    field_order = [
        "username", "first_name", "last_name", "email", "phone",
        "password", "specialization", "experience_years",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        if self.instance.pk:
            user = self.instance.user
            self.fields["username"].initial = user.username
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["email"].initial = user.email
            self.fields["phone"].initial = user.phone

    def clean_username(self):
        username = self.cleaned_data["username"]
        qs = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.user_id)
        if qs.exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("password"):
            self.add_error("password", "Password is required for a new trainer.")
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        data = self.cleaned_data
        user = self.instance.user if self.instance.pk else User(role=User.Role.TRAINER)
        user.username = data["username"]
        user.first_name = data["first_name"]
        user.last_name = data["last_name"]
        user.email = data["email"]
        user.phone = data["phone"]
        if data.get("password"):
            user.set_password(data["password"])
        user.save()

        trainer = super().save(commit=False)
        trainer.user = user
        if commit:
            trainer.save()
        return trainer