from django.shortcuts import render, redirect
from .models import Product, Category
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .forms import SignUpForm, UpdateUserForm
from django import forms
from django.shortcuts import render, redirect, get_object_or_404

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
     categories = Category.objects.all()
     return render(request, 'category_summary.html', {'categories':categories})



def category(request, foo):
     # Replace Hyphens with Spaces
     foo = foo.replace('-', ' ')
     # Grab the category from the url
     try:
          # Look up the category
          category = Category.objects.get(name=foo)
          products = Product.objects.filter(category=category)
          return render (request, 'category.html', {'products':products, 'category':category})
     except:
          messages.success(request, ("That category doesn't exist."))
          return redirect('home')


def product(request, pk):
    product = get_object_or_404(Product, id=pk)

    return render(request, 'product.html', {
        'product': product
    })


def home(request):
    products = Product.objects.all()
    return render(request, 'home.html', {'products':products})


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
                "You Have Registered Successfully."
            )

            return redirect('home')

        else:
            messages.error(
                request,
                "Please correct the errors below."
            )

    else:
        form = SignUpForm()

    return render(request, 'register.html', {'form': form})
