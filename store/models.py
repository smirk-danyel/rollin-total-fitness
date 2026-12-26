import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.utils import timezone


# Create customerprofile
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    date_modified = models.DateTimeField(auto_now=True)
    phone = models.CharField(max_length=20, blank=True)
    address1 = models.CharField(max_length=100, blank=True)
    address2 = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=50, blank=True)
    county = models.CharField(max_length=50, blank=True)
    postcode = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.user.username


# Create a user profile by default when user signs up
def create_profile(sender, instance, created, **kwargs):
    if created:
        user_profile = Profile(user=instance)
        user_profile.save()


# Automate the profile thing
post_save.connect(create_profile, sender=User)


# Categories of products
class Category(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "categories"


# Customers
class Customer(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=10)
    email = models.EmailField(max_length=100)
    password = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# All of our products
class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(default=0, decimal_places=2, max_digits=6)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, default=1)
    description = models.CharField(max_length=250, default="", blank=True, null=True)
    image = models.ImageField(upload_to="uploads/product/")
    # Add sale stuff
    is_sale = models.BooleanField(default=False)
    sale_price = models.DecimalField(default=0, decimal_places=2, max_digits=6)
    # Inventory management
    track_inventory = models.BooleanField(default=False)

    stock_quantity = models.PositiveIntegerField(default=0)

    low_stock_threshold = models.PositiveIntegerField(default=5)

    def __str__(self):
        return self.name


# Inventory stock movement history
class StockMovement(models.Model):
    MOVEMENT_TYPES = [
        ("RESTOCK", "Restock"),
        ("SALE", "Sale"),
        ("CANCEL", "Order Cancellation"),
        ("ADJUSTMENT", "Stock Adjustment"),
        ("RETURN", "Customer Return"),
        ("DAMAGE", "Damaged Stock"),
    ]

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="stock_movements"
    )

    movement_type = models.CharField(
        max_length=20, choices=MOVEMENT_TYPES, default="ADJUSTMENT"
    )

    # Positive values add stock; negative values remove stock.
    quantity_change = models.IntegerField()

    stock_before = models.PositiveIntegerField()
    stock_after = models.PositiveIntegerField()

    reason = models.CharField(max_length=255)

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Stock Movement"
        verbose_name_plural = "Stock Movements"

    def __str__(self):
        return f"{self.product.name} - {self.get_movement_type_display()}"


# DELIVERY ZONES
class DeliveryZone(models.Model):
    name = models.CharField(max_length=100, unique=True)

    areas_covered = models.TextField(
        blank=True,
        help_text="List the towns, estates or locations covered by this zone.",
    )

    fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    is_active = models.BooleanField(default=True)

    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = "Delivery Zone"
        verbose_name_plural = "Delivery Zones"

    def __str__(self):
        return f"{self.name} - KSh {self.fee:,.2f}"


# Customer orders
class Order(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("CONFIRMED", "Confirmed"),
        ("PROCESSING", "Processing"),
        ("SHIPPED", "Shipped"),
        ("DELIVERED", "Delivered"),
        ("CANCELLED", "Cancelled"),
    ]

    PAYMENT_STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PAID", "Paid"),
        ("FAILED", "Failed"),
        ("REFUNDED", "Refunded"),
    ]

    DELIVERY_METHOD_CHOICES = [
        ("DELIVERY", "Home Delivery"),
        ("PICKUP", "Customer Pickup"),
    ]

    # Registered customers can be linked to their account.
    # Guest orders are also supported.
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )

    # Customer details captured when the order is placed.
    customer_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100)
    phone = models.CharField(max_length=20)

    # Delivery information
    address1 = models.CharField(max_length=150)
    address2 = models.CharField(max_length=150, blank=True)
    city = models.CharField(max_length=50)
    county = models.CharField(max_length=50)
    postcode = models.CharField(max_length=20, blank=True)
    delivery_notes = models.TextField(blank=True)
    delivery_method = models.CharField(
        max_length=10,
        choices=DELIVERY_METHOD_CHOICES,
        default="DELIVERY",
    )

    delivery_zone = models.ForeignKey(
        DeliveryZone,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )

    # Preserve the zone name even if its configuration changes.
    delivery_zone_name = models.CharField(max_length=100, blank=True)

    # Financial details
    subtotal = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    delivery_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    total = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    # Order and payment tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")

    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES, default="PENDING"
    )

    payment_method = models.CharField(max_length=30, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)

    # Manual refund tracking
    refund_reference = models.CharField(max_length=100, blank=True)

    refunded_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    refunded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_refunds",
    )

    checkout_token = models.UUIDField(
        null=True,
        blank=True,
        unique=True,
        editable=False,
    )

    created_at = models.DateTimeField(default=timezone.now, editable=False)

    updated_at = models.DateTimeField(default=timezone.now)

    @property
    def order_number(self):
        if self.pk:
            return f"RTF-{self.pk:06d}"
        return "New order"

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.order_number} - {self.customer_name}"

    class Meta:
        ordering = ["-created_at"]


# Individual products belonging to an order
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="order_items"
    )

    # Preserve the product name and price at purchase time.
    product_name = models.CharField(max_length=100, blank=True)

    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    line_total = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )

    def save(self, *args, **kwargs):
        if not self.product_name and self.product_id:
            self.product_name = self.product.name

        self.line_total = self.unit_price * self.quantity

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

    class Meta:
        ordering = ["id"]


# Customer Wishlist
class WishlistItem(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="wishlist_items"
    )

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="wishlisted_by"
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-added_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"], name="unique_user_wishlist_product"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"
