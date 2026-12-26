from django import forms
from django.contrib.auth.forms import (
    PasswordChangeForm,
    UserChangeForm,
    UserCreationForm,
)
from django.contrib.auth.models import User

from .models import Category, DeliveryZone, Product, Profile


class UserInfoForm(forms.ModelForm):
    phone = forms.CharField(
        label="",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone"}),
        required=False,
    )
    address1 = forms.CharField(
        label="",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Address 1"}
        ),
        required=False,
    )
    address2 = forms.CharField(
        label="",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Address 2"}
        ),
        required=False,
    )
    city = forms.CharField(
        label="",
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "City"}),
        required=False,
    )
    county = forms.CharField(
        label="",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "County"}
        ),
        required=False,
    )
    postcode = forms.CharField(
        label="",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Postcode"}
        ),
        required=False,
    )

    class Meta:
        model = Profile
        fields = ("phone", "address1", "address2", "city", "county", "postcode")


class UpdateUserForm(UserChangeForm):
    password = None

    email = forms.EmailField(
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Email Address"}
        ),
        required=False,
    )

    first_name = forms.CharField(
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "First Name"}
        ),
        required=False,
    )

    last_name = forms.CharField(
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Last Name"}
        ),
        required=False,
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
        help_texts = {
            "username": "",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "placeholder": "User Name"}
        )

        self.fields["username"].label = ""
        self.fields["username"].help_text = ""


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        label="",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Email Address"}
        ),
    )
    first_name = forms.CharField(
        label="",
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "First Name"}
        ),
    )
    last_name = forms.CharField(
        label="",
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Last Name"}
        ),
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs["class"] = "form-control"
        self.fields["username"].widget.attrs["placeholder"] = "User Name"
        self.fields["username"].label = ""
        self.fields["username"].help_text = (
            '<span class="form-text text-muted"><small>'
            "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
            "</small></span>"
        )


class ChangePasswordForm(PasswordChangeForm):
    old_password = forms.CharField(
        label="",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Current Password"}
        ),
    )
    new_password1 = forms.CharField(
        label="",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "New Password"}
        ),
    )
    new_password2 = forms.CharField(
        label="",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Confirm New Password"}
        ),
    )

    # ==========================================


# PRODUCT MANAGEMENT FORM
# ==========================================


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product

        fields = [
            "name",
            "category",
            "description",
            "price",
            "is_sale",
            "sale_price",
            "image",
            "track_inventory",
            "stock_quantity",
            "low_stock_threshold",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter product name",
                }
            ),
            "category": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Describe this product...",
                }
            ),
            "price": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "Regular selling price",
                }
            ),
            "sale_price": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "Discounted selling price",
                }
            ),
            "image": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                }
            ),
            "is_sale": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
            "track_inventory": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
            "stock_quantity": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                }
            ),
            "low_stock_threshold": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                }
            ),
        }

        labels = {
            "name": "Product Name",
            "category": "Product Category",
            "description": "Product Description",
            "price": "Regular Price (KSh)",
            "is_sale": "Product On Sale",
            "sale_price": "Sale Price (KSh)",
            "image": "Product Image",
            "track_inventory": "Enable Inventory Tracking",
            "stock_quantity": "Available Stock",
            "low_stock_threshold": "Low Stock Alert Threshold",
        }

        # ==========================================


# CATEGORY MANAGEMENT FORM
# ==========================================


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter category name",
                }
            ),
        }

        labels = {
            "name": "Category Name",
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        existing = Category.objects.filter(name__iexact=name)

        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise forms.ValidationError("A category with this name already exists.")

        return name


# ==========================================
# DELIVERY ZONE MANAGEMENT FORM
# ==========================================


class DeliveryZoneForm(forms.ModelForm):
    class Meta:
        model = DeliveryZone

        fields = [
            "name",
            "areas_covered",
            "fee",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter estate or delivery area",
                }
            ),
            "areas_covered": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "List estates, streets or locations covered",
                }
            ),
            "fee": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "Delivery fee in KSh",
                }
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "display_order": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0",
                }
            ),
        }

        labels = {
            "name": "Estate / Delivery Area",
            "areas_covered": "Areas Covered",
            "fee": "Delivery Fee (KSh)",
            "is_active": "Available for customers",
            "display_order": "Display Order",
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        existing = DeliveryZone.objects.filter(name__iexact=name)

        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise forms.ValidationError(
                "A delivery zone with this name already exists."
            )

        return name
