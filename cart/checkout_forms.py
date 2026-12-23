import re

from django import forms
from django.core.exceptions import ValidationError


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label="Full name",
        max_length=100,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "Enter your full name",
                "autocomplete": "name",
            }
        ),
    )

    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "you@example.com",
                "autocomplete": "email",
            }
        ),
    )

    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "e.g. 0712345678",
                "autocomplete": "tel",
            }
        ),
    )

    address1 = forms.CharField(
        label="Delivery Address",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "House/building, street, area and nearby landmark",
                "autocomplete": "street-address",
            }
        ),
    )

    city = forms.CharField(
        label="Town / City",
        max_length=50,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "Town or city",
                "autocomplete": "address-level2",
            }
        ),
    )

    county = forms.CharField(
        label="County",
        max_length=50,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "County",
                "autocomplete": "address-level1",
            }
        ),
    )

    postcode = forms.CharField(
        label="Postcode",
        max_length=20,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "rtf-checkout-input",
                "placeholder": "Optional",
                "autocomplete": "postal-code",
            }
        ),
    )

    delivery_notes = forms.CharField(
        label="Delivery instructions",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "rtf-checkout-input rtf-checkout-textarea",
                "placeholder": "Any directions or additional delivery information?",
                "rows": 3,
            }
        ),
    )


def clean_phone(self):
    phone = self.cleaned_data["phone"].strip()
    digits = re.sub(r"\D", "", phone)

    if not 9 <= len(digits) <= 15:
        raise ValidationError(
            "Enter a valid phone number, including the country code if applicable."
        )

    return phone
