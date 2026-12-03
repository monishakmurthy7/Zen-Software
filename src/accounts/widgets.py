from django import forms

DMY = "%d-%m-%Y"
INPUT_FORMATS = [DMY, "%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d"]


class DMYDateInput(forms.DateInput):
    def __init__(self, attrs=None):
        base = {
            "placeholder": "DD-MM-YYYY",
            "maxlength": "10",
            "inputmode": "numeric",
            "autocomplete": "off",
            "data-dmy": "1",
        }
        base.update(attrs or {})
        super().__init__(attrs=base, format=DMY)


def use_dmy_dates(form):
    """Turn every date field of a form into a type-in DD-MM-YYYY box."""
    for field in form.fields.values():
        if isinstance(field, forms.DateField):
            css = field.widget.attrs.get("class", "form-control")
            required = field.widget.is_required
            field.widget = DMYDateInput(attrs={"class": css})
            field.widget.is_required = required
            field.input_formats = INPUT_FORMATS
