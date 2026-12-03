from django import forms

from .models import Payment


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["student", "amount", "paid_on", "method", "note"]
        labels = {"paid_on": "Payment date", "amount": "Amount (₹)"}
        widgets = {
            "paid_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = self.fields[
            "student"
        ].queryset.select_related("user")
        self.fields["student"].label_from_instance = (
            lambda s: f"{s.student_id} - {s.user.get_full_name() or s.user.username}"
        )
        for field in self.fields.values():
            css = (
                "form-select"
                if isinstance(field.widget, forms.Select)
                else "form-control"
            )
            field.widget.attrs.setdefault("class", css)

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Amount must be more than 0.")
        return amount
