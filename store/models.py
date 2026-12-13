from django.db import models
import datetime
from django.contrib.auth.models import User
from django.db.models.signals import post_save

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
        verbose_name_plural = 'categories'


# Customers
class Customer(models.Model):
    first_name =  models.CharField(max_length=50)
    last_name =  models.CharField(max_length=50)
    phone =  models.CharField(max_length=10)
    email =  models.EmailField(max_length=100)
    password =  models.CharField(max_length=100)


    def __str__(self):
            return f'{self.first_name} {self.last_name}'


# All of our products
class Product(models.Model):
    name =  models.CharField(max_length=100)
    price = models.DecimalField(default=0, decimal_places=2, max_digits=6)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, default=1)
    description =  models.CharField(max_length=250, default='', blank=True, null=True)
    image = models.ImageField(upload_to='uploads/product/')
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
        ('RESTOCK', 'Restock'),
        ('SALE', 'Sale'),
        ('ADJUSTMENT', 'Stock Adjustment'),
        ('RETURN', 'Customer Return'),
        ('DAMAGE', 'Damaged Stock'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_TYPES,
        default='ADJUSTMENT'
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
        related_name='stock_movements'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Stock Movement'
        verbose_name_plural = 'Stock Movements'

    def __str__(self):
        return f"{self.product.name} - {self.get_movement_type_display()}"

# Customer orders
class Order(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    address = models.CharField(max_length=100, default='', blank=False)
    phone = models.CharField(max_length=10, default='', blank=False)
    date = models.DateField(default=datetime.datetime.today)
    status = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.product.name} - {self.customer}"



# Customer Wishlist
class WishlistItem(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='wishlist_items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlisted_by'
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-added_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_user_wishlist_product'
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.product.name}"