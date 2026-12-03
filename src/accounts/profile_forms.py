from django import forms
from django.contrib.auth.forms import PasswordChangeForm

from .models import User


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField(help_text="You log in with this email.")

    class Meta:
        model = User
        fields = ["phone", "photo"]
        widgets = {"photo": forms.ClearableFileInput(attrs={"accept": "image/*"})}

    field_order = ["full_name", "email", "phone", "photo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["full_name"].initial = (
            self.instance.get_full_name() or self.instance.username
        )
        self.fields["email"].initial = self.instance.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email) | User.objects.filter(
            username__iexact=email
        )
        if User.objects.filter(pk=self.instance.pk).exists():
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and hasattr(photo, "size") and photo.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Photo must be smaller than 2 MB.")
        return photo

    def save(self, commit=True):
        user = super().save(commit=False)
        data = self.cleaned_data
        first, _, last = data["full_name"].strip().partition(" ")
        user.first_name = first
        user.last_name = last.strip()
        user.email = data["email"]
        user.username = data["email"]
        if commit:
            user.save()
        return user


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
        self.fields["old_password"].widget.attrs["autocomplete"] = "current-password"
        self.fields["new_password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["new_password2"].widget.attrs["autocomplete"] = "new-password"
