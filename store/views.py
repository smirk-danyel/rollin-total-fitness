from django.shortcuts import render, redirect
from .models import (
    Product,
    Category,
    Profile,
    WishlistItem,
    StockMovement,
)
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .forms import (
    SignUpForm,
    UpdateUserForm,
    ChangePasswordForm,
    UserInfoForm,
    ProductForm,
)
from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Case, When, F, DecimalField
from django.db import models
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth.decorators import user_passes_test
from django.db import transaction

def get_wishlist_product_ids(user):
    if user.is_authenticated:
        return set(
            WishlistItem.objects.filter(
                user=user
            ).values_list('product_id', flat=True)
        )

    return set()


def search(request):
    searched = ''
    search_results = Product.objects.none()

    if request.method == "POST":
        searched = request.POST.get('searched', '').strip()

        if searched:
            search_results = Product.objects.filter(
                     models.Q(name__icontains=searched) |
                     models.Q(category__name__icontains=searched)
).distinct()

    hero_product = Product.objects.filter(
        name__iexact="Mutant Mass Extreme"
    ).exclude(image='').first()

    return render(request, "search.html", {
        'searched': searched,
        'search_results': search_results,
        'hero_product': hero_product,
    })

def update_info(request, pk):
    if request.user.is_authenticated:
              current_user = Profile.objects.get(user__id=request.user.id)
              form = UserInfoForm(request.POST or None, instance=current_user)
    
              if form.is_valid():
                   form.save()
                   messages.success(request, ("Your Info Has Been Updated!"))
                   return redirect('home')
              return render(request, 'update_info.html', {'form': form})
    else:
              messages.success(request, ("You Must Be Logged In To Access This Page."))
              return redirect('home')
   
def update_user(request, pk):
     if request.user.is_authenticated:
          current_user = User.objects.get(id=request.user.id)
          user_form = UpdateUserForm(request.POST or None, instance=current_user)

          if user_form.is_valid():
               user_form.save()

               login(request, current_user)
               messages.success(request, ("You Have Updated Your Profile Successfully."))
               return redirect('home')
          return render(request, 'update_user.html', {'user_form': user_form})
     else:
          messages.success(request, ("You Must Be Logged In To Update Your Profile."))
          return redirect('home')



def category_summary(request):
    categories = Category.objects.all().order_by('name')

    products = Product.objects.select_related('category').annotate(
        catalogue_price=Case(
            When(
                is_sale=True,
                sale_price__gt=0,
                then=F('sale_price')
            ),
            default=F('price'),
            output_field=DecimalField(
                max_digits=8,
                decimal_places=2
            )
        )
    )

    # Category filter
    selected_category = request.GET.get('category', '')
    selected_category_id = None

    if selected_category.isdigit():
        selected_category_id = int(selected_category)
        products = products.filter(category_id=selected_category_id)

    # Price filter
    selected_price = request.GET.get('price', '')

    if selected_price == 'under_3000':
        products = products.filter(catalogue_price__lt=3000)

    elif selected_price == '3000_4500':
        products = products.filter(
            catalogue_price__gte=3000,
            catalogue_price__lte=4500
        )

    elif selected_price == 'over_4500':
        products = products.filter(catalogue_price__gt=4500)

    # Sale filter
    sale_only = request.GET.get('sale') == '1'

    if sale_only:
        products = products.filter(
            is_sale=True,
            sale_price__gt=0
        )

    # Sorting
    sort_option = request.GET.get('sort', 'default')

    if sort_option == 'price_low':
        products = products.order_by('catalogue_price')

    elif sort_option == 'price_high':
        products = products.order_by('-catalogue_price')

    elif sort_option == 'name_asc':
        products = products.order_by('name')

    elif sort_option == 'name_desc':
        products = products.order_by('-name')

    else:
        sort_option = 'default'
        products = products.order_by('id')

    return render(request, 'category_summary.html', {
        'categories': categories,
        'products': products,
        'selected_category_id': selected_category_id,
        'selected_price': selected_price,
        'sale_only': sale_only,
        'sort_option': sort_option,
        'wishlist_product_ids': get_wishlist_product_ids(request.user),
    })





def category(request, foo):
    # Convert URL hyphens to spaces, e.g. mass-gainer -> Mass Gainer
    category_name = foo.replace('-', ' ')

    try:
        category = Category.objects.get(name__iexact=category_name)
    except Category.DoesNotExist:
        # Check the original URL value too, e.g. pre-workout -> Pre-Workout
        try:
            category = Category.objects.get(name__iexact=foo)
        except Category.DoesNotExist:
            messages.error(request, "That category doesn't exist.")
            return redirect('home')

    categories = Category.objects.all().order_by('name')

    products = Product.objects.filter(
        category=category
    ).select_related('category').annotate(
        catalogue_price=Case(
            When(
                is_sale=True,
                sale_price__gt=0,
                then=F('sale_price')
            ),
            default=F('price'),
            output_field=DecimalField(
                max_digits=8,
                decimal_places=2
            )
        )
    )

    # Price filter
    selected_price = request.GET.get('price', '')

    if selected_price == 'under_3000':
        products = products.filter(catalogue_price__lt=3000)

    elif selected_price == '3000_4500':
        products = products.filter(
            catalogue_price__gte=3000,
            catalogue_price__lte=4500
        )

    elif selected_price == 'over_4500':
        products = products.filter(catalogue_price__gt=4500)

    # Sale filter
    sale_only = request.GET.get('sale') == '1'

    if sale_only:
        products = products.filter(
            is_sale=True,
            sale_price__gt=0
        )

    # Sorting
    sort_option = request.GET.get('sort', 'default')

    if sort_option == 'price_low':
        products = products.order_by('catalogue_price')

    elif sort_option == 'price_high':
        products = products.order_by('-catalogue_price')

    elif sort_option == 'name_asc':
        products = products.order_by('name')

    elif sort_option == 'name_desc':
        products = products.order_by('-name')

    else:
        sort_option = 'default'
        products = products.order_by('id')

    return render(request, 'category.html', {
        'products': products,
        'category': category,
        'categories': categories,
        'selected_price': selected_price,
        'sale_only': sale_only,
        'sort_option': sort_option,
        'wishlist_product_ids': get_wishlist_product_ids(request.user),
    })





def product(request, pk):
    product = get_object_or_404(Product, id=pk)

    return render(request, 'product.html', {
        'product': product,
        'wishlist_product_ids': get_wishlist_product_ids(request.user),
    })

def home(request):
    all_products = Product.objects.all()

    hero_creatine = all_products.filter(
        name__icontains='creatine',
        image__isnull=False
    ).exclude(image='').order_by('id').first()

    hero_c4 = all_products.filter(
        name__icontains='c4',
        image__isnull=False
    ).exclude(image='').order_by('id').first()

    products = all_products.order_by('-id')[:4]

    categories = Category.objects.all().order_by('name')

    for category in categories:
        category.featured_product = Product.objects.filter(
            category=category,
            image__isnull=False
        ).exclude(
            image=''
        ).order_by('-id').first()

    return render(request, 'home.html', {
        'products': products,
        'hero_creatine': hero_creatine,
        'hero_c4': hero_c4,
        'categories': categories,
        'wishlist_product_ids': get_wishlist_product_ids(request.user),
    })

def about(request):
    products = Product.objects.all()

    # Use Mutant Mass Extreme as the central product
    hero_product = products.filter(
        name__iexact="Mutant Mass Extreme"
    ).first()

    # Use the first product as a fallback if Mutant Mass is unavailable
    if hero_product is None:
        hero_product = products.first()

    # Get four other products for the floating images
    if hero_product:
        supporting_products = products.exclude(
            id=hero_product.id
        )[:4]
    else:
        supporting_products = Product.objects.none()

    return render(request, 'about.html', {
        'hero_product': hero_product,
        'supporting_products': supporting_products,
    })


def login_user(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, ("Successfully Logged In!"))
            return redirect('home')
        else:
             messages.success(request, ("There was an error,please try again!"))
             return redirect('login')


    else:
          return render(request, 'login.html', {})







def logout_user(request):
     logout(request)
     messages.success(request, ("You have been logged out!"))
     return redirect('home')




def register_user(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)

        if form.is_valid():
            user = form.save()

            # Log in the newly registered user
            login(request, user)

            messages.success(
                request,
                "Username Created - Please fill out your info below"
            )

            return redirect('update_info', pk=user.pk)

        else:
            messages.error(
                request,
                "Please correct the errors below."
            )

    else:
        form = SignUpForm()

    return render(request, 'register.html', {'form': form})

def body_assessment(request):
    return render(request, 'body_assessment.html')


def customized_meal_plan(request):
    return render(request, 'customized_meal_plan.html')


# ==========================================
# CUSTOMER WISHLIST
# ==========================================

def wishlist(request):
    if not request.user.is_authenticated:
        messages.info(request, "Please log in to view your wishlist.")
        return redirect('login')

    wishlist_items = WishlistItem.objects.filter(
        user=request.user
    ).select_related('product', 'product__category')

    return render(request, 'wishlist.html', {
        'wishlist_items': wishlist_items,
    })


def wishlist_return_url(request):
    next_url = request.POST.get('next')

    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return next_url

    return None


@login_required(login_url='login')
@require_POST
def wishlist_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    item, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product=product
    )

    if created:
        messages.success(request, "Product added to your wishlist.")
    else:
        messages.info(request, "This product is already in your wishlist.")

    return redirect(wishlist_return_url(request) or 'wishlist')


@login_required(login_url='login')
@require_POST
def wishlist_remove(request, product_id):
    item = get_object_or_404(
        WishlistItem,
        user=request.user,
        product_id=product_id
    )

    item.delete()

    messages.success(request, "Product removed from your wishlist.")

    return redirect(wishlist_return_url(request) or 'wishlist')

# ==========================================
# STAFF INVENTORY MANAGEMENT
# ==========================================

@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def inventory_dashboard(request):

    products = Product.objects.select_related('category').all()

    # Search products by name or category.
    search_query = request.GET.get('q', '').strip()

    if search_query:
        products = products.filter(
            models.Q(name__icontains=search_query) |
            models.Q(category__name__icontains=search_query)
        )

    # Filter by category.
    selected_category = request.GET.get('category', '')

    if selected_category.isdigit():
        products = products.filter(category_id=int(selected_category))
    else:
        selected_category = ''

    # Filter by inventory status.
    selected_status = request.GET.get('status', 'all')

    if selected_status == 'low':
        products = products.filter(
            track_inventory=True,
            stock_quantity__gt=0,
            stock_quantity__lte=F('low_stock_threshold')
        )

    elif selected_status == 'out':
        products = products.filter(
            track_inventory=True,
            stock_quantity=0
        )

    elif selected_status == 'healthy':
        products = products.filter(
            track_inventory=True,
            stock_quantity__gt=F('low_stock_threshold')
        )

    elif selected_status == 'untracked':
        products = products.filter(track_inventory=False)

    tracked_products = Product.objects.filter(track_inventory=True)

    context = {
        'products': products.order_by('name'),
        'categories': Category.objects.all().order_by('name'),
        'search_query': search_query,
        'selected_category': selected_category,
        'selected_status': selected_status,

        'total_products': Product.objects.count(),
        'tracked_products': tracked_products.count(),

        'low_stock_count': tracked_products.filter(
            stock_quantity__gt=0,
            stock_quantity__lte=F('low_stock_threshold')
        ).count(),

        'out_of_stock_count': tracked_products.filter(
            stock_quantity=0
        ).count(),

        'untracked_count': Product.objects.filter(
            track_inventory=False
        ).count(),

        'recent_movements': StockMovement.objects.select_related(
            'product',
            'created_by'
        )[:8],
    }

    return render(
        request,
        'inventory/dashboard.html',
        context
    )


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def inventory_adjust(request, product_id):

    product = get_object_or_404(Product, pk=product_id)

    if not product.track_inventory:
        messages.error(
            request,
            "Enable inventory tracking for this product first."
        )
        return redirect('inventory_dashboard')

    if request.method == 'POST':

        try:
            quantity = int(request.POST.get('quantity', ''))
        except (TypeError, ValueError):
            messages.error(request, "Enter a valid stock quantity.")
            return redirect('inventory_adjust', product_id=product.id)

        action = request.POST.get('action')
        reason = request.POST.get('reason', '').strip()

        actions = {
            'restock': ('RESTOCK', 1),
            'return': ('RETURN', 1),
            'damage': ('DAMAGE', -1),
            'correction_add': ('ADJUSTMENT', 1),
            'correction_remove': ('ADJUSTMENT', -1),
        }

        if action not in actions:
            messages.error(request, "Select a valid stock movement.")
            return redirect('inventory_adjust', product_id=product.id)

        if quantity <= 0:
            messages.error(request, "Quantity must be greater than zero.")
            return redirect('inventory_adjust', product_id=product.id)

        if not reason:
            messages.error(request, "Please provide a reason for this change.")
            return redirect('inventory_adjust', product_id=product.id)

        movement_type, direction = actions[action]

        with transaction.atomic():

            product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=product_id
            )

            if not product.track_inventory:
                messages.error(
                    request,
                    "Enable inventory tracking for this product first."
                )
                return redirect('inventory_dashboard')

            stock_before = product.stock_quantity
            stock_after = stock_before + (quantity * direction)

            if stock_after < 0:
                messages.error(
                    request,
                    "This adjustment would make stock negative."
                )
                return redirect('inventory_adjust', product_id=product.id)

            product.stock_quantity = stock_after
            product.save(update_fields=['stock_quantity'])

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
            request,
            f"Stock updated for {product.name}. New quantity: {stock_after}."
        )

        return redirect('inventory_dashboard')

    return render(
        request,
        'inventory/adjust_stock.html',
        {'product': product}
    )

    # ==========================================
# MAIN MANAGEMENT ENTRY POINT
# ==========================================

@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def management_dashboard(request):
    return redirect('inventory_dashboard')

    # ==========================================
# CUSTOM PRODUCT MANAGEMENT
# ==========================================

@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def management_products(request):

    products = Product.objects.select_related('category').all()

    search_query = request.GET.get('q', '').strip()
    selected_category = request.GET.get('category', '')

    if search_query:
        products = products.filter(
            models.Q(name__icontains=search_query) |
            models.Q(category__name__icontains=search_query)
        )

    if selected_category.isdigit():
        products = products.filter(
            category_id=int(selected_category)
        )
    else:
        selected_category = ''

    context = {
    'products': products.order_by('name'),
    'categories': Category.objects.all().order_by('name'),
    'search_query': search_query,
    'selected_category': selected_category,

    'total_products': Product.objects.count(),

    'sale_count': Product.objects.filter(
        is_sale=True,
        sale_price__gt=0
    ).count(),

    'tracked_count': Product.objects.filter(
        track_inventory=True
    ).count(),
}

    return render(
        request,
        'management/products.html',
        context
    )


@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def management_product_form(request, product_id=None):

    product = None

    if product_id is not None:
        product = get_object_or_404(Product, pk=product_id)

    if request.method == 'POST':

        with transaction.atomic():

            if product_id is not None:
                product = get_object_or_404(
                    Product.objects.select_for_update(),
                    pk=product_id
                )

                tracking_before = product.track_inventory
                stock_before = (
                    product.stock_quantity if tracking_before else 0
                )

                form = ProductForm(
                    request.POST,
                    request.FILES,
                    instance=product
                )

            else:
                tracking_before = False
                stock_before = 0

                form = ProductForm(
                    request.POST,
                    request.FILES
                )

            if form.is_valid():

                product = form.save()

                if product.track_inventory:

                    stock_change = product.stock_quantity - stock_before

                    if stock_change != 0:

                        StockMovement.objects.create(
                            product=product,
                            movement_type='ADJUSTMENT',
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

                messages.success(
                    request,
                    f"{product.name} was saved successfully."
                )

                return redirect('management_products')

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        'management/product_form.html',
        {
            'form': form,
            'product': product,
            'is_edit': product is not None,
        }
    )

    # ==========================================
# CUSTOM STOCK MOVEMENT HISTORY
# ==========================================

@user_passes_test(
    lambda user: user.is_authenticated and user.is_staff,
    login_url='login'
)
def management_stock_history(request):

    movements = StockMovement.objects.select_related(
        'product',
        'created_by'
    ).all()

    search_query = request.GET.get('q', '').strip()
    selected_type = request.GET.get('type', '')

    if search_query:
        movements = movements.filter(
            models.Q(product__name__icontains=search_query) |
            models.Q(reason__icontains=search_query) |
            models.Q(created_by__username__icontains=search_query)
        )

    valid_types = dict(StockMovement.MOVEMENT_TYPES)

    if selected_type in valid_types:
        movements = movements.filter(
            movement_type=selected_type
        )
    else:
        selected_type = ''

    context = {
        'movements': movements,
        'search_query': search_query,
        'selected_type': selected_type,
        'movement_types': StockMovement.MOVEMENT_TYPES,
        'total_movements': StockMovement.objects.count(),
    }

    return render(
        request,
        'management/stock_history.html',
        context
    )