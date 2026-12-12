from django.shortcuts import render, redirect
from .models import Product, Category, Profile
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .forms import SignUpForm, UpdateUserForm, ChangePasswordForm, UserInfoForm
from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Case, When, F, DecimalField
from django.db import models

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
    })





def product(request, pk):
    product = get_object_or_404(Product, id=pk)

    return render(request, 'product.html', {
        'product': product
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
