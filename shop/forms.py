import re

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Order


class OrderForm(forms.ModelForm):
    # "Asal tuzog'i": odam ko'rmaydi va to'ldirmaydi, spam-botlar to'ldiradi.
    website = forms.CharField(
        required=False,
        label="Website",
        widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}),
    )

    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "comment"]
        labels = {
            "full_name": _("Ism"),
            "phone": _("Telefon"),
            "address": _("Manzil"),
            "comment": _("Izoh"),
        }
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "comment": forms.Textarea(attrs={"rows": 2}),
            "phone": forms.TextInput(
                attrs={"placeholder": "+998 90 123 45 67", "inputmode": "tel", "autocomplete": "tel"}
            ),
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
        }

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 2:
            raise forms.ValidationError(_("Ismingizni to'liq kiriting."))
        return name

    def clean_phone(self):
        """+998XXXXXXXXX ko'rinishiga keltiradi. 9 xonali (operator + raqam) ham qabul qilinadi."""
        digits = re.sub(r"\D", "", self.cleaned_data["phone"])
        if len(digits) == 9:
            digits = "998" + digits
        if len(digits) != 12 or not digits.startswith("998"):
            raise forms.ValidationError(
                _("Telefon raqamini to'g'ri kiriting. Masalan: +998 90 123 45 67")
            )
        return "+" + digits

    @property
    def is_spam(self):
        return bool(self.cleaned_data.get("website"))
