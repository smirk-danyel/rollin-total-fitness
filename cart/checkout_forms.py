import re

from django import forms
from django.core.exceptions import ValidationError

from store.models import DeliveryZone


class DeliveryZoneSelect(forms.Select):
    def create_option(
        self, name, value, label, selected, index, subindex=None, attrs=None
    ):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs
        )

        zone = getattr(value, "instance", None)

        if zone:
            option["attrs"]["data-fee"] = str(zone.fee)

        return option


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

    delivery_method = forms.ChoiceField(
        label="Delivery Method",
        choices=[
            ("DELIVERY", "Home Delivery"),
            ("PICKUP", "Customer Pickup"),
        ],
        initial="DELIVERY",
        widget=forms.RadioSelect(),
    )

    delivery_zone = forms.ModelChoiceField(
        label="Delivery Area",
        queryset=DeliveryZone.objects.none(),
        required=False,
        empty_label="Select your delivery area",
        widget=DeliveryZoneSelect(attrs={"class": "rtf-checkout-input"}),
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

    checkout_token = forms.UUIDField(widget=forms.HiddenInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["delivery_zone"].queryset = DeliveryZone.objects.filter(
            is_active=True
        )

        delivery_method = (
            self.data.get("delivery_method")
            if self.is_bound
            else self.initial.get("delivery_method", "DELIVERY")
        )

        if delivery_method == "PICKUP":
            self.fields["address1"].required = False
            self.fields["city"].required = False
            self.fields["county"].required = False

    def clean(self):
        cleaned_data = super().clean()

        delivery_method = cleaned_data.get("delivery_method")
        delivery_zone = cleaned_data.get("delivery_zone")

        if delivery_method == "DELIVERY" and not delivery_zone:
            self.add_error(
                "delivery_zone",
                "Please select your delivery area.",
            )

        if delivery_method == "PICKUP":
            cleaned_data["delivery_zone"] = None

        return cleaned_data

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        digits = re.sub(r"\D", "", phone)

        if not 9 <= len(digits) <= 15:
            raise ValidationError(
                "Enter a valid phone number, including the country code if applicable."
            )

        return phone
