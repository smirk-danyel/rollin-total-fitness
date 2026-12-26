from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import models, transaction
from django.db.models import Case, DecimalField, F, When
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from .forms import (
    CategoryForm,
    ChangePasswordForm,
    DeliveryZoneForm,
    ProductForm,
    SignUpForm,
    UpdateUserForm,
    UserInfoForm,
)
from .models import (
    Category,
    DeliveryZone,
    Order,
    OrderItem,
    Product,
    Profile,
    StockMovement,
    WishlistItem,
)


def get_wishlist_product_ids(user):
    if user.is_authenticated:
        return set(
            WishlistItem.objects.filter(user=user).values_list("product_id", flat=True)
        )

    return set()


def search(request):
    searched = request.GET.get("searched", "").strip()
    search_results = Product.objects.none()

    if searched:
        search_results = Product.objects.filter(
            models.Q(name__icontains=searched)
            | models.Q(category__name__icontains=searched)
        ).distinct()

    hero_product = (
        Product.objects.filter(name__iexact="Mutant Mass Extreme")
        .exclude(image="")
        .first()
    )

    return render(
        request,
        "search.html",
        {
            "searched": searched,
            "search_results": search_results,
            "hero_product": hero_product,
        },
    )


@login_required(login_url="login")
@require_http_methods(["GET", "POST"])
def update_info(request, pk):
    if pk != request.user.pk:
        raise Http404

    current_profile, created = Profile.objects.get_or_create(user=request.user)

    form = UserInfoForm(
        request.POST if request.method == "POST" else None,
        instance=current_profile,
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your information has been updated!")
        return redirect("home")

    return render(request, "update_info.html", {"form": form})


@login_required(login_url="login")
@require_http_methods(["GET", "POST"])
def update_user(request, pk):
    if pk != request.user.pk:
        raise Http404

    current_user = request.user

    user_form = UpdateUserForm(
        request.POST if request.method == "POST" else None,
        instance=current_user,
    )

    if request.method == "POST" and user_form.is_valid():
        user_form.save()

        messages.success(request, "You have updated your profile successfully.")
        return redirect("home")

    return render(
        request,
        "update_user.html",
        {"user_form": user_form},
    )


def category_summary(request):
    categories = Category.objects.all().order_by("name")

    products = Product.objects.select_related("category").annotate(
        catalogue_price=Case(
            When(is_sale=True, sale_price__gt=0, then=F("sale_price")),
            default=F("price"),
            output_field=DecimalField(max_digits=8, decimal_places=2),
        )
    )

    # Category filter
    selected_category = request.GET.get("category", "")
    selected_category_id = None

    if selected_category.isdigit():
        selected_category_id = int(selected_category)
        products = products.filter(category_id=selected_category_id)

    # Price filter
    selected_price = request.GET.get("price", "")

    if selected_price == "under_3000":
        products = products.filter(catalogue_price__lt=3000)

    elif selected_price == "3000_4500":
        products = products.filter(catalogue_price__gte=3000, catalogue_price__lte=4500)

    elif selected_price == "over_4500":
        products = products.filter(catalogue_price__gt=4500)

    # Sale filter
    sale_only = request.GET.get("sale") == "1"

    if sale_only:
        products = products.filter(is_sale=True, sale_price__gt=0)

    # Sorting
    sort_option = request.GET.get("sort", "default")

    if sort_option == "price_low":
        products = products.order_by("catalogue_price")

    elif sort_option == "price_high":
        products = products.order_by("-catalogue_price")

    elif sort_option == "name_asc":
        products = products.order_by("name")

    elif sort_option == "name_desc":
        products = products.order_by("-name")

    else:
        sort_option = "default"
        products = products.order_by("id")

    return render(
        request,
        "category_summary.html",
        {
            "categories": categories,
            "products": products,
            "selected_category_id": selected_category_id,
            "selected_price": selected_price,
            "sale_only": sale_only,
            "sort_option": sort_option,
            "wishlist_product_ids": get_wishlist_product_ids(request.user),
        },
    )


def category(request, category_id):
    try:
        category = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        messages.error(request, "That category doesn't exist.")
        return redirect("home")

    categories = Category.objects.all().order_by("name")

    products = (
        Product.objects.filter(category=category)
        .select_related("category")
        .annotate(
            catalogue_price=Case(
                When(is_sale=True, sale_price__gt=0, then=F("sale_price")),
                default=F("price"),
                output_field=DecimalField(max_digits=8, decimal_places=2),
            )
        )
    )

    # Price filter
    selected_price = request.GET.get("price", "")

    if selected_price == "under_3000":
        products = products.filter(catalogue_price__lt=3000)

    elif selected_price == "3000_4500":
        products = products.filter(catalogue_price__gte=3000, catalogue_price__lte=4500)

    elif selected_price == "over_4500":
        products = products.filter(catalogue_price__gt=4500)

    # Sale filter
    sale_only = request.GET.get("sale") == "1"

    if sale_only:
        products = products.filter(is_sale=True, sale_price__gt=0)

    # Sorting
    sort_option = request.GET.get("sort", "default")

    if sort_option == "price_low":
        products = products.order_by("catalogue_price")

    elif sort_option == "price_high":
        products = products.order_by("-catalogue_price")

    elif sort_option == "name_asc":
        products = products.order_by("name")

    elif sort_option == "name_desc":
        products = products.order_by("-name")

    else:
        sort_option = "default"
        products = products.order_by("id")

    return render(
        request,
        "category.html",
        {
            "products": products,
            "category": category,
            "categories": categories,
            "selected_price": selected_price,
            "sale_only": sale_only,
            "sort_option": sort_option,
            "wishlist_product_ids": get_wishlist_product_ids(request.user),
        },
    )


def product(request, pk):
    product = get_object_or_404(Product, id=pk)

    return render(
        request,
        "product.html",
        {
            "product": product,
            "wishlist_product_ids": get_wishlist_product_ids(request.user),
        },
    )


def home(request):
    all_products = Product.objects.all()

    hero_creatine = (
        all_products.filter(
            name__iexact="Creatine Monohydrate",
            image__icontains="applied-nutrition",
        )
        .exclude(image="")
        .first()
    )

    hero_c4 = (
        all_products.filter(name__icontains="c4", image__isnull=False)
        .exclude(image="")
        .order_by("id")
        .first()
    )

    popular_products = [
        all_products.filter(id=product_id).first()
        for product_id in [10, 16, 36, 38, 39]
    ]
    popular_products = [product for product in popular_products if product]
    products = all_products.order_by("-id")[:4]

    categories = Category.objects.all().order_by("name")

    for category in categories:
        if category.name == "Pre-Workout" and hero_c4:
            category.featured_product = hero_c4
        else:
            category.featured_product = (
                Product.objects.filter(category=category, image__isnull=False)
                .exclude(image="")
                .order_by("-id")
                .first()
            )

    return render(
        request,
        "home.html",
        {
            "products": products,
            "hero_creatine": hero_creatine,
            "hero_c4": hero_c4,
            "popular_products": popular_products,
            "categories": categories,
            "wishlist_product_ids": get_wishlist_product_ids(request.user),
        },
    )


def about(request):
    products = Product.objects.all()

    # Use Mutant Mass Extreme as the central product
    hero_product = products.filter(name__iexact="Mutant Mass Extreme").first()

    # Use the first product as a fallback if Mutant Mass is unavailable
    if hero_product is None:
        hero_product = products.first()

    # Get four other products for the floating images
    if hero_product:
        supporting_products = products.exclude(id=hero_product.id)[:4]
    else:
        supporting_products = Product.objects.none()

    return render(
        request,
        "about.html",
        {
            "hero_product": hero_product,
            "supporting_products": supporting_products,
        },
    )


def login_user(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, ("Successfully Logged In!"))
            return redirect("home")
        else:
            messages.success(request, ("There was an error,please try again!"))
            return redirect("login")

    else:
        return render(request, "login.html", {})


@require_POST
def logout_user(request):
    logout(request)
    messages.success(request, "You have been logged out!", extra_tags="danger")
    return redirect("home")


def register_user(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            user = form.save()

            # Log in the newly registered user
            login(request, user)

            messages.success(
                request, "Username Created - Please fill out your info below"
            )

            return redirect("update_info", pk=user.pk)

        else:
            messages.error(request, "Please correct the errors below.")

    else:
        form = SignUpForm()

    return render(request, "register.html", {"form": form})


def body_assessment(request):
    return render(request, "body_assessment.html")


def customized_meal_plan(request):
    return render(request, "customized_meal_plan.html")


# ==========================================
# CUSTOMER ORDER HISTORY
# ==========================================


@login_required(login_url="login")
def customer_order_history(request):
    # Only show orders belonging to the signed-in customer.
    all_orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items__product")
        .order_by("-created_at", "-id")
    )

    total_orders = all_orders.count()

    # Group orders to match the customer order page design.
    shipping_statuses = [
        "PENDING",
        "CONFIRMED",
        "PROCESSING",
        "SHIPPED",
    ]

    status_groups = [
        (
            "SHIPPING",
            "On Shipping",
            all_orders.filter(status__in=shipping_statuses).count(),
        ),
        (
            "ARRIVED",
            "Arrived",
            all_orders.filter(status="DELIVERED").count(),
        ),
        (
            "CANCELLED",
            "Cancelled",
            all_orders.filter(status="CANCELLED").count(),
        ),
    ]

    # Apply the selected order group.
    selected_status = request.GET.get("status", "").upper()

    orders = all_orders

    if selected_status == "SHIPPING":
        orders = orders.filter(status__in=shipping_statuses)
    elif selected_status == "ARRIVED":
        orders = orders.filter(status="DELIVERED")
    elif selected_status == "CANCELLED":
        orders = orders.filter(status="CANCELLED")
    else:
        selected_status = ""

    # Paginate the filtered order history.
    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "orders": page_obj.object_list,
        "page_obj": page_obj,
        "total_orders": total_orders,
        "selected_status": selected_status,
        "status_groups": status_groups,
    }

    return render(
        request,
        "customer/order_history.html",
        context,
    )


@login_required(login_url="login")
def customer_order_detail(request, order_id):
    # Only the owner of the order can access its details.
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product"),
        pk=order_id,
        user=request.user,
    )

    order_items = order.items.all()

    context = {
        "order": order,
        "order_items": order_items,
    }

    return render(
        request,
        "customer/order_detail.html",
        context,
    )


@login_required(login_url="login")
@require_POST
def wishlist_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    item, created = WishlistItem.objects.get_or_create(
        user=request.user, product=product
    )

    if created:
        messages.success(request, "Product added to your wishlist.")
    else:
        messages.info(request, "This product is already in your wishlist.")

    return redirect(wishlist_return_url(request) or "wishlist")


def wishlist(request):
    if not request.user.is_authenticated:
        messages.info(request, "Please log in to view your wishlist.")
        return redirect("login")

    wishlist_items = WishlistItem.objects.filter(user=request.user).select_related(
        "product", "product__category"
    )

    saved_product_ids = wishlist_items.values_list("product_id", flat=True)

    recommended_products = (
        Product.objects.exclude(pk__in=saved_product_ids)
        .select_related("category")
        .order_by("-id")[:4]
    )

    return render(
        request,
        "wishlist.html",
        {
            "wishlist_items": wishlist_items,
            "recommended_products": recommended_products,
        },
    )


def wishlist_return_url(request):
    next_url = request.POST.get("next")

    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url

    return None


@login_required(login_url="login")
@require_POST
def wishlist_remove(request, product_id):
    item = get_object_or_404(WishlistItem, user=request.user, product_id=product_id)

    item.delete()

    messages.success(request, "Product removed from your wishlist.")

    return redirect(wishlist_return_url(request) or "wishlist")


# ==========================================
# STAFF INVENTORY MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def inventory_dashboard(request):

    products = Product.objects.select_related("category").all()

    # Search products by name or category.
    search_query = request.GET.get("q", "").strip()

    if search_query:
        products = products.filter(
            models.Q(name__icontains=search_query)
            | models.Q(category__name__icontains=search_query)
        )

    # Filter by category.
    selected_category = request.GET.get("category", "")

    if selected_category.isdigit():
        products = products.filter(category_id=int(selected_category))
    else:
        selected_category = ""

    # Filter by inventory status.
    selected_status = request.GET.get("status", "all")

    if selected_status == "low":
        products = products.filter(
            track_inventory=True,
            stock_quantity__gt=0,
            stock_quantity__lte=F("low_stock_threshold"),
        )

    elif selected_status == "out":
        products = products.filter(track_inventory=True, stock_quantity=0)

    elif selected_status == "healthy":
        products = products.filter(
            track_inventory=True, stock_quantity__gt=F("low_stock_threshold")
        )

    elif selected_status == "untracked":
        products = products.filter(track_inventory=False)

    tracked_products = Product.objects.filter(track_inventory=True)

    context = {
        "products": Paginator(products.order_by("name"), 15).get_page(
            request.GET.get("page")
        ),
        "categories": Category.objects.all().order_by("name"),
        "search_query": search_query,
        "selected_category": selected_category,
        "selected_status": selected_status,
        "total_products": Product.objects.count(),
        "tracked_products": tracked_products.count(),
        "healthy_products": tracked_products.filter(
            stock_quantity__gt=F("low_stock_threshold")
        ).count(),
        "low_stock_count": tracked_products.filter(
            stock_quantity__gt=0, stock_quantity__lte=F("low_stock_threshold")
        ).count(),
        "out_of_stock_count": tracked_products.filter(stock_quantity=0).count(),
        "untracked_count": Product.objects.filter(track_inventory=False).count(),
        "recent_movements": StockMovement.objects.select_related(
            "product", "created_by"
        ).order_by("-created_at", "-id")[:8],
    }

    return render(request, "inventory/dashboard.html", context)


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def inventory_adjust(request, product_id):

    product = get_object_or_404(Product, pk=product_id)

    if not product.track_inventory:
        messages.error(request, "Enable inventory tracking for this product first.")
        return redirect("inventory_dashboard")

    if request.method == "POST":
        try:
            quantity = int(request.POST.get("quantity", ""))
        except (TypeError, ValueError):
            messages.error(request, "Enter a valid stock quantity.")
            return redirect("inventory_adjust", product_id=product.id)

        action = request.POST.get("action")
        reason = request.POST.get("reason", "").strip()

        actions = {
            "restock": ("RESTOCK", 1),
            "return": ("RETURN", 1),
            "damage": ("DAMAGE", -1),
            "correction_add": ("ADJUSTMENT", 1),
            "correction_remove": ("ADJUSTMENT", -1),
        }

        if action not in actions:
            messages.error(request, "Select a valid stock movement.")
            return redirect("inventory_adjust", product_id=product.id)

        if quantity <= 0:
            messages.error(request, "Quantity must be greater than zero.")
            return redirect("inventory_adjust", product_id=product.id)

        if not reason:
            messages.error(request, "Please provide a reason for this change.")
            return redirect("inventory_adjust", product_id=product.id)

        movement_type, direction = actions[action]

        with transaction.atomic():
            product = get_object_or_404(
                Product.objects.select_for_update(), pk=product_id
            )

            if not product.track_inventory:
                messages.error(
                    request, "Enable inventory tracking for this product first."
                )
                return redirect("inventory_dashboard")

            stock_before = product.stock_quantity
            stock_after = stock_before + (quantity * direction)

            if stock_after < 0:
                messages.error(request, "This adjustment would make stock negative.")
                return redirect("inventory_adjust", product_id=product.id)

            product.stock_quantity = stock_after
            product.save(update_fields=["stock_quantity"])

            StockMovement.objects.create(
                product=product,
                movement_type=movement_type,
                quantity_change=quantity * direction,
                stock_before=stock_before,
                stock_after=stock_after,
                reason=reason,
                created_by=request.user,
            )

        messages.success(
            request, f"Stock updated for {product.name}. New quantity: {stock_after}."
        )

        return redirect("inventory_dashboard")

    return render(request, "inventory/adjust_stock.html", {"product": product})

    # ==========================================


# MAIN MANAGEMENT ENTRY POINT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def management_dashboard(request):

    # SALES AND REVENUE
    paid_orders = Order.objects.filter(payment_status="PAID")

    total_revenue = paid_orders.aggregate(total=models.Sum("total"))["total"] or 0

    total_paid_orders = paid_orders.count()

    # ORDER STATISTICS
    total_orders = Order.objects.count()

    pending_orders = Order.objects.filter(status="PENDING").count()

    confirmed_orders = Order.objects.filter(status="CONFIRMED").count()

    processing_orders = Order.objects.filter(status="PROCESSING").count()

    shipped_orders = Order.objects.filter(status="SHIPPED").count()

    delivered_orders = Order.objects.filter(status="DELIVERED").count()

    cancelled_orders = Order.objects.filter(status="CANCELLED").count()

    unpaid_orders = Order.objects.filter(payment_status="PENDING").count()

    # CUSTOMER STATISTICS
    total_customers = User.objects.filter(is_staff=False, is_superuser=False).count()

    # INVENTORY STATISTICS
    tracked_products = Product.objects.filter(track_inventory=True)

    total_products = Product.objects.count()

    low_stock_products = tracked_products.filter(
        stock_quantity__gt=0, stock_quantity__lte=models.F("low_stock_threshold")
    ).count()

    out_of_stock_products = tracked_products.filter(stock_quantity=0).count()

    # RECENT ACTIVITY
    recent_orders = Order.objects.order_by("-created_at", "-id")[:5]

    recent_movements = StockMovement.objects.select_related(
        "product", "created_by"
    ).order_by("-created_at", "-id")[:5]

    context = {
        "total_revenue": total_revenue,
        "total_paid_orders": total_paid_orders,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "confirmed_orders": confirmed_orders,
        "processing_orders": processing_orders,
        "shipped_orders": shipped_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "unpaid_orders": unpaid_orders,
        "total_customers": total_customers,
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "out_of_stock_products": out_of_stock_products,
        "recent_orders": recent_orders,
        "recent_movements": recent_movements,
    }

    return render(request, "management/dashboard.html", context)

    # ==========================================


# CUSTOM PRODUCT MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def management_products(request):

    products = Product.objects.select_related("category").all()

    search_query = request.GET.get("q", "").strip()
    selected_category = request.GET.get("category", "")

    if search_query:
        products = products.filter(
            models.Q(name__icontains=search_query)
            | models.Q(category__name__icontains=search_query)
        )

    if selected_category.isdigit():
        products = products.filter(category_id=int(selected_category))
    else:
        selected_category = ""

    context = {
        "products": products.order_by("name"),
        "categories": Category.objects.all().order_by("name"),
        "search_query": search_query,
        "selected_category": selected_category,
        "total_products": Product.objects.count(),
        "sale_count": Product.objects.filter(is_sale=True, sale_price__gt=0).count(),
        "tracked_count": Product.objects.filter(track_inventory=True).count(),
    }

    return render(request, "management/products.html", context)


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def management_product_form(request, product_id=None):

    product = None

    if product_id is not None:
        product = get_object_or_404(Product, pk=product_id)

    if request.method == "POST":
        with transaction.atomic():
            if product_id is not None:
                product = get_object_or_404(
                    Product.objects.select_for_update(), pk=product_id
                )

                tracking_before = product.track_inventory
                stock_before = product.stock_quantity if tracking_before else 0

                form = ProductForm(request.POST, request.FILES, instance=product)

            else:
                tracking_before = False
                stock_before = 0

                form = ProductForm(request.POST, request.FILES)

            if form.is_valid():
                product = form.save()

                if product.track_inventory:
                    stock_change = product.stock_quantity - stock_before

                    if stock_change != 0:
                        StockMovement.objects.create(
                            product=product,
                            movement_type="ADJUSTMENT",
                            quantity_change=stock_change,
                            stock_before=stock_before,
                            stock_after=product.stock_quantity,
                            reason=(
                                "Opening stock recorded from product management."
                                if not tracking_before
                                else "Manual stock adjustment from product management."
                            ),
                            created_by=request.user,
                        )

                messages.success(request, f"{product.name} was saved successfully.")

                return redirect("management_products")

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "management/product_form.html",
        {
            "form": form,
            "product": product,
            "is_edit": product is not None,
        },
    )

    # ==========================================


# CUSTOM STOCK MOVEMENT HISTORY
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff, login_url="login"
)
def management_stock_history(request):

    movements = StockMovement.objects.select_related("product", "created_by").all()

    search_query = request.GET.get("q", "").strip()
    selected_type = request.GET.get("type", "")

    if search_query:
        movements = movements.filter(
            models.Q(product__name__icontains=search_query)
            | models.Q(reason__icontains=search_query)
            | models.Q(created_by__username__icontains=search_query)
        )

    valid_types = dict(StockMovement.MOVEMENT_TYPES)

    if selected_type in valid_types:
        movements = movements.filter(movement_type=selected_type)
    else:
        selected_type = ""

    context = {
        "movements": movements,
        "search_query": search_query,
        "selected_type": selected_type,
        "movement_types": StockMovement.MOVEMENT_TYPES,
        "total_movements": StockMovement.objects.count(),
    }

    return render(request, "management/stock_history.html", context)


# ==========================================
# CUSTOM ORDER MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_orders(request):

    orders = Order.objects.select_related("user").prefetch_related("items").all()

    # Search orders.
    search_query = request.GET.get("q", "").strip()

    if search_query:
        order_search = (
            models.Q(customer_name__icontains=search_query)
            | models.Q(email__icontains=search_query)
            | models.Q(phone__icontains=search_query)
        )

        # Also allow searching by order number, e.g. RTF-000025.
        order_reference = search_query.upper()

        if order_reference.startswith("RTF-"):
            order_reference = order_reference[4:]

        if order_reference.isdigit():
            order_search |= models.Q(pk=int(order_reference))

        orders = orders.filter(order_search)

    # Filter by order status.
    selected_status = request.GET.get("status", "")
    valid_statuses = dict(Order.STATUS_CHOICES)

    if selected_status in valid_statuses:
        orders = orders.filter(status=selected_status)
    else:
        selected_status = ""

    # Filter by payment status.
    selected_payment = request.GET.get("payment_status", "")
    valid_payment_statuses = dict(Order.PAYMENT_STATUS_CHOICES)

    if selected_payment in valid_payment_statuses:
        orders = orders.filter(payment_status=selected_payment)
    else:
        selected_payment = ""

    # Newest orders first.
    orders = orders.order_by("-created_at")

    # Pagination.
    paginator = Paginator(orders, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "orders": page_obj.object_list,
        "page_obj": page_obj,
        "search_query": search_query,
        "selected_status": selected_status,
        "selected_payment": selected_payment,
        "status_choices": Order.STATUS_CHOICES,
        "payment_status_choices": Order.PAYMENT_STATUS_CHOICES,
        # Summary statistics.
        "total_orders": Order.objects.count(),
        "pending_orders": Order.objects.filter(status="PENDING").count(),
        "paid_orders": Order.objects.filter(payment_status="PAID").count(),
        "unpaid_orders": Order.objects.filter(payment_status="PENDING").count(),
    }

    return render(request, "management/orders.html", context)


# ==========================================
# CUSTOMER MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_customers(request):
    base_customers = User.objects.filter(
        is_staff=False,
        is_superuser=False,
    )

    customers = base_customers.select_related("profile").annotate(
        order_count=models.Count("orders", distinct=True)
    )

    # Search by name, username, email or phone number.
    search_query = request.GET.get("q", "").strip()

    if search_query:
        customers = customers.filter(
            models.Q(username__icontains=search_query)
            | models.Q(first_name__icontains=search_query)
            | models.Q(last_name__icontains=search_query)
            | models.Q(email__icontains=search_query)
            | models.Q(profile__phone__icontains=search_query)
        )

    customers = customers.order_by("-date_joined")

    # Pagination.
    paginator = Paginator(customers, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "customers": page_obj.object_list,
        "page_obj": page_obj,
        "search_query": search_query,
        "total_customers": base_customers.count(),
        "customers_with_orders": base_customers.filter(orders__isnull=False)
        .distinct()
        .count(),
        "customers_without_orders": base_customers.filter(orders__isnull=True).count(),
        "matching_customers": paginator.count,
    }

    return render(request, "management/customers.html", context)


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_customer_detail(request, customer_id):

    # Only registered customer accounts may be viewed here.
    customer = get_object_or_404(
        User.objects.filter(
            is_staff=False,
            is_superuser=False,
        ),
        pk=customer_id,
    )

    # Retrieve the profile safely, even if an account has no profile.
    profile = Profile.objects.filter(user=customer).first()

    # Show only orders explicitly linked to this account.
    orders = Order.objects.filter(user=customer).order_by("-created_at")

    total_orders = orders.count()

    paid_orders = orders.filter(payment_status="PAID")

    total_paid = paid_orders.aggregate(total=models.Sum("total"))["total"] or 0

    # Paginate order history.
    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "customer": customer,
        "profile": profile,
        "orders": page_obj.object_list,
        "page_obj": page_obj,
        "total_orders": total_orders,
        "paid_orders": paid_orders.count(),
        "total_paid": total_paid,
    }

    return render(
        request,
        "management/customer_detail.html",
        context,
    )


# ==========================================
# ORDER DETAILS
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_order_detail(request, order_id):

    order = get_object_or_404(
        Order.objects.select_related("user").prefetch_related("items__product"),
        pk=order_id,
    )

    order_items = order.items.all()

    status_transitions = {
        "PENDING": ["CONFIRMED"],
        "CONFIRMED": ["PROCESSING"],
        "PROCESSING": ["SHIPPED"],
        "SHIPPED": ["DELIVERED"],
        "DELIVERED": [],
        "CANCELLED": [],
    }

    allowed_statuses = status_transitions.get(order.status, [])

    available_statuses = [
        (value, label)
        for value, label in Order.STATUS_CHOICES
        if value in allowed_statuses
    ]

    context = {
        "order": order,
        "order_items": order_items,
        "available_statuses": available_statuses,
    }

    return render(
        request,
        "management/order_detail.html",
        context,
    )

    # ==========================================


# UPDATE ORDER STATUS
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
def management_order_update_status(request, order_id):

    transitions = {
        "PENDING": ["CONFIRMED"],
        "CONFIRMED": ["PROCESSING"],
        "PROCESSING": ["SHIPPED"],
        "SHIPPED": ["DELIVERED"],
        "DELIVERED": [],
        "CANCELLED": [],
    }

    new_status = request.POST.get("status", "").strip()

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
        )

        allowed_statuses = transitions.get(order.status, [])

        if new_status not in allowed_statuses:
            messages.error(
                request,
                "That order status change is not permitted.",
            )

        elif new_status == "CONFIRMED":
            order_items = list(
                order.items.select_related("product").order_by("product_id", "id")
            )

            product_ids = {item.product_id for item in order_items}

            locked_products = {
                product.pk: product
                for product in Product.objects.select_for_update()
                .filter(pk__in=product_ids)
                .order_by("pk")
            }

            if len(locked_products) != len(product_ids):
                messages.error(
                    request,
                    "One or more products are unavailable. Please review this order.",
                )

            else:
                quantities = {}

                for item in order_items:
                    quantities[item.product_id] = (
                        quantities.get(item.product_id, 0) + item.quantity
                    )

                tracked_quantities = {
                    product_id: quantity
                    for product_id, quantity in quantities.items()
                    if locked_products[product_id].track_inventory
                }

                order_reason = f"Order {order.order_number}"

                existing_movements = list(
                    StockMovement.objects.select_for_update().filter(
                        movement_type="SALE",
                        reason=order_reason,
                    )
                )

                recorded_quantities = {}

                for movement in existing_movements:
                    if movement.quantity_change >= 0:
                        recorded_quantities["invalid"] = True
                        break

                    recorded_quantities[movement.product_id] = recorded_quantities.get(
                        movement.product_id, 0
                    ) + abs(movement.quantity_change)

                if existing_movements and recorded_quantities != tracked_quantities:
                    messages.error(
                        request,
                        "Existing stock movements do not match this order. "
                        "Please review the inventory history before confirming.",
                    )

                else:
                    stock_errors = []

                    if not existing_movements:
                        for product_id, quantity in tracked_quantities.items():
                            product = locked_products[product_id]

                            if quantity > product.stock_quantity:
                                stock_errors.append(
                                    f"{product.name}: only "
                                    f"{product.stock_quantity} units remain."
                                )

                    if stock_errors:
                        messages.error(
                            request,
                            "Cannot confirm this order. " + " ".join(stock_errors),
                        )

                    else:
                        if not existing_movements:
                            for product_id, quantity in tracked_quantities.items():
                                product = locked_products[product_id]

                                stock_before = product.stock_quantity
                                stock_after = stock_before - quantity

                                product.stock_quantity = stock_after
                                product.save(update_fields=["stock_quantity"])

                                StockMovement.objects.create(
                                    product=product,
                                    movement_type="SALE",
                                    quantity_change=-quantity,
                                    stock_before=stock_before,
                                    stock_after=stock_after,
                                    reason=order_reason,
                                    created_by=request.user,
                                )

                        order.status = "CONFIRMED"
                        order.save(update_fields=["status", "updated_at"])

                        messages.success(
                            request,
                            f"{order.order_number} confirmed successfully.",
                        )

        elif (
            new_status in ["PROCESSING", "SHIPPED", "DELIVERED"]
            and order.payment_status != "PAID"
        ):
            messages.error(
                request,
                "Verify the M-Pesa payment before processing this order.",
            )

        else:
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])

            messages.success(
                request,
                f"{order.order_number} updated to {order.get_status_display()}.",
            )

    return redirect(
        "management_order_detail",
        order_id=order_id,
    )
    # ==========================================


# CANCEL ORDER AND RESTORE INVENTORY
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
def management_order_cancel(request, order_id):

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
        )

        if order.status == "CANCELLED":
            messages.info(request, "This order has already been cancelled.")

        elif order.status not in ["PENDING", "CONFIRMED", "PROCESSING"]:
            messages.error(
                request,
                "This order cannot be cancelled at its current stage.",
            )

        elif order.payment_status == "PAID":
            messages.error(
                request,
                "This order has been paid. Record the refund before cancelling it.",
            )

        else:
            order_reason = f"Order {order.order_number}"
            cancellation_reason = f"Cancellation of {order.order_number}"

            already_restored = StockMovement.objects.filter(
                movement_type="CANCEL",
                reason=cancellation_reason,
            ).exists()

            if already_restored:
                messages.error(
                    request,
                    "Stock restoration has already been recorded for this order. "
                    "Please review its stock history.",
                )
            else:
                sale_movements = list(
                    StockMovement.objects.select_for_update()
                    .filter(
                        movement_type="SALE",
                        reason=order_reason,
                    )
                    .order_by("product_id", "id")
                )

                if any(movement.quantity_change >= 0 for movement in sale_movements):
                    messages.error(
                        request,
                        "An invalid sale movement was found. "
                        "Cancellation was stopped to protect inventory.",
                    )
                else:
                    product_ids = {movement.product_id for movement in sale_movements}

                    locked_products = {
                        product.pk: product
                        for product in Product.objects.select_for_update()
                        .filter(pk__in=product_ids)
                        .order_by("pk")
                    }

                    for movement in sale_movements:
                        product = locked_products[movement.product_id]

                        quantity_to_restore = abs(movement.quantity_change)
                        stock_before = product.stock_quantity
                        stock_after = stock_before + quantity_to_restore

                        product.stock_quantity = stock_after
                        product.save(update_fields=["stock_quantity"])

                        StockMovement.objects.create(
                            product=product,
                            movement_type="CANCEL",
                            quantity_change=quantity_to_restore,
                            stock_before=stock_before,
                            stock_after=stock_after,
                            reason=cancellation_reason,
                            created_by=request.user,
                        )

                    order.status = "CANCELLED"
                    order.save(update_fields=["status", "updated_at"])

                    messages.success(
                        request,
                        f"{order.order_number} was cancelled successfully.",
                    )

    return redirect(
        "management_order_detail",
        order_id=order_id,
    )

    # ==========================================


# VERIFY MANUAL M-PESA PAYMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
def management_order_mark_paid(request, order_id):

    reference = request.POST.get("payment_reference", "").strip().upper()

    if not reference:
        messages.error(request, "Enter the verified M-Pesa transaction reference.")
        return redirect("management_order_detail", order_id=order_id)

    if len(reference) > 100:
        messages.error(request, "The payment reference is too long.")
        return redirect("management_order_detail", order_id=order_id)

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
        )

        if order.status == "CANCELLED":
            messages.error(request, "A cancelled order cannot be marked as paid.")

        elif order.payment_status in ["PAID", "REFUNDED"]:
            messages.error(
                request, "This order already has a recorded payment outcome."
            )

        elif (
            Order.objects.filter(
                payment_method__iexact="M-Pesa",
                payment_reference__iexact=reference,
            )
            .exclude(pk=order.pk)
            .exists()
        ):
            messages.error(
                request,
                "This M-Pesa reference is already recorded against another order.",
            )

        else:
            order.payment_method = "M-Pesa"
            order.payment_reference = reference
            order.payment_status = "PAID"

            order.save(
                update_fields=[
                    "payment_method",
                    "payment_reference",
                    "payment_status",
                    "updated_at",
                ]
            )

            messages.success(
                request,
                f"Payment for {order.order_number} recorded successfully.",
            )

    return redirect("management_order_detail", order_id=order_id)


# ==========================================
# VERIFY MANUAL M-PESA REFUND
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
def management_order_mark_refunded(request, order_id):

    reference = request.POST.get("refund_reference", "").strip().upper()

    if not reference:
        messages.error(request, "Enter the verified M-Pesa refund reference.")
        return redirect("management_order_detail", order_id=order_id)

    if len(reference) > 100:
        messages.error(request, "The refund reference is too long.")
        return redirect("management_order_detail", order_id=order_id)

    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=order_id,
        )

        if order.status == "CANCELLED":
            messages.error(request, "This order has already been cancelled.")

        elif order.payment_status == "REFUNDED":
            messages.error(request, "This order has already been refunded.")

        elif order.payment_status != "PAID":
            messages.error(
                request,
                "Only verified paid orders can be refunded.",
            )

        elif order.payment_method.casefold() != "m-pesa":
            messages.error(
                request,
                "This refund workflow is currently for M-Pesa payments.",
            )

        elif (
            Order.objects.filter(
                payment_method__iexact="M-Pesa",
                refund_reference__iexact=reference,
            )
            .exclude(pk=order.pk)
            .exists()
        ):
            messages.error(
                request,
                "This M-Pesa refund reference is already recorded.",
            )

        else:
            order.payment_status = "REFUNDED"
            order.refund_reference = reference
            order.refunded_at = timezone.now()
            order.refunded_by = request.user

            order.save(
                update_fields=[
                    "payment_status",
                    "refund_reference",
                    "refunded_at",
                    "refunded_by",
                    "updated_at",
                ]
            )

            messages.success(
                request,
                f"Refund for {order.order_number} recorded successfully.",
            )

    return redirect(
        "management_order_detail",
        order_id=order_id,
    )

    # ==========================================


# CATEGORY MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_categories(request):

    categories = Category.objects.annotate(
        product_count=models.Count("product")
    ).order_by("name")

    search_query = request.GET.get("q", "").strip()

    if search_query:
        categories = categories.filter(name__icontains=search_query)

    context = {
        "categories": categories,
        "search_query": search_query,
        "total_categories": Category.objects.count(),
        "total_products": Product.objects.count(),
    }

    return render(request, "management/categories.html", context)


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_category_form(request, category_id=None):

    category = None

    if category_id is not None:
        category = get_object_or_404(Category, pk=category_id)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)

        if form.is_valid():
            category = form.save()

            messages.success(
                request,
                f"Category '{category.name}' saved successfully.",
            )

            return redirect("management_categories")

    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "management/category_form.html",
        {
            "form": form,
            "category": category,
            "is_edit": category is not None,
        },
    )


# ==========================================
# DELIVERY ZONE MANAGEMENT
# ==========================================


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
def management_delivery_zones(request):

    zones = DeliveryZone.objects.annotate(order_count=models.Count("orders")).order_by(
        "name"
    )

    search_query = request.GET.get("q", "").strip()

    if search_query:
        zones = zones.filter(
            models.Q(name__icontains=search_query)
            | models.Q(areas_covered__icontains=search_query)
        )

    context = {
        "zones": zones,
        "search_query": search_query,
        "total_zones": DeliveryZone.objects.count(),
        "active_zones": DeliveryZone.objects.filter(is_active=True).count(),
        "inactive_zones": DeliveryZone.objects.filter(is_active=False).count(),
    }

    return render(request, "management/delivery_zones.html", context)


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_http_methods(["GET", "POST"])
def management_delivery_zone_form(request, zone_id=None):

    zone = None

    if zone_id is not None:
        zone = get_object_or_404(DeliveryZone, pk=zone_id)

    if request.method == "POST":
        form = DeliveryZoneForm(request.POST, instance=zone)

        if form.is_valid():
            with transaction.atomic():
                zone = form.save(commit=False)
                zone.save()

                # Keep all delivery zones alphabetically ordered.
                ordered_zones = list(DeliveryZone.objects.order_by("name"))

                for position, item in enumerate(ordered_zones, start=1):
                    item.display_order = position

                DeliveryZone.objects.bulk_update(
                    ordered_zones,
                    ["display_order"],
                )

            messages.success(
                request,
                f"Delivery zone '{zone.name}' saved successfully.",
            )

            return redirect("management_delivery_zones")

    else:
        form = DeliveryZoneForm(instance=zone)

    return render(
        request,
        "management/delivery_zone_form.html",
        {
            "form": form,
            "zone": zone,
            "is_edit": zone is not None,
        },
    )


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url="login",
)
@require_POST
def management_delivery_zone_toggle(request, zone_id):

    zone = get_object_or_404(DeliveryZone, pk=zone_id)

    zone.is_active = not zone.is_active
    zone.save(update_fields=["is_active"])

    status = "activated" if zone.is_active else "deactivated"

    messages.success(
        request,
        f"Delivery zone '{zone.name}' has been {status}.",
    )

    return redirect("management_delivery_zones")
