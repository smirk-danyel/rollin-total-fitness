from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse, Http404
from django.shortcuts import render, get_object_or_404, redirect

from store.models import Product, Profile, Order, OrderItem, StockMovement
from .cart import Cart
from .checkout_forms import CheckoutForm


def get_product_price(product):
    """Return the currently applicable product price."""
    if (
        product.is_sale
        and product.sale_price is not None
        and product.sale_price > 0
    ):
        return product.sale_price

    return product.price


def get_checkout_items(cart):
    """Build a clean list of products, quantities and totals."""

    products = list(
        cart.get_prods()
        .select_related("category")
        .order_by("id")
    )

    existing_ids = {str(product.id) for product in products}

    # Remove products that no longer exist.
    for product_id in list(cart.cart.keys()):
        if product_id not in existing_ids:
            cart.delete(product_id)

    items = []
    subtotal = Decimal("0.00")

    for product in products:
        try:
            quantity = int(cart.cart.get(str(product.id), 0))
        except (TypeError, ValueError):
            cart.delete(product.id)
            continue

        if quantity < 1:
            cart.delete(product.id)
            continue

        unit_price = get_product_price(product)
        line_total = unit_price * quantity

        items.append({
            "product": product,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": line_total,
        })

        subtotal += line_total

    return items, subtotal


def cart_summary(request):
    cart = Cart(request)

    cart_products = cart.get_prods()
    quantities = cart.get_quants()

    for product in cart_products:
        product.cart_quantity = int(
            quantities.get(str(product.id), 0)
        )

        product.cart_unit_price = get_product_price(product)

        product.cart_line_total = (
            product.cart_unit_price * product.cart_quantity
        )

    totals = cart.cart_total()

    return render(request, "cart_summary.html", {
        "cart_products": cart_products,
        "quantities": quantities,
        "totals": totals,
    })


def cart_add(request):
    cart = Cart(request)

    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse(
            {"error": "Invalid request."},
            status=400
        )

    try:
        product_id = int(request.POST.get("product_id"))
        product_qty = int(request.POST.get("quantity") or 1)
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Invalid product or quantity."},
            status=400
        )

    if product_qty < 1:
        return JsonResponse(
            {"error": "Quantity must be at least one."},
            status=400
        )

    product = get_object_or_404(Product, id=product_id)

    current_quantity = int(cart.cart.get(str(product.id), 0))
    requested_quantity = current_quantity + product_qty

    if (
        product.track_inventory
        and requested_quantity > product.stock_quantity
    ):
        return JsonResponse({
            "error": (
                f"Only {product.stock_quantity} units of "
                f"{product.name} are currently available."
            )
        }, status=400)

    cart.add(product=product, quantity=product_qty)

    messages.success(request, "Product added to cart.")

    return JsonResponse({"qty": len(cart)})


def cart_delete(request):
    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse(
            {"error": "Invalid request."},
            status=400
        )

    cart = Cart(request)

    try:
        product_id = int(request.POST.get("product_id"))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Invalid product."},
            status=400
        )

    cart.delete(product=product_id)

    messages.success(request, "Item removed from shopping cart.")

    return JsonResponse({"product": product_id})


def cart_update(request):
    cart = Cart(request)

    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse(
            {"error": "Invalid request."},
            status=400
        )

    try:
        product_id = int(request.POST.get("product_id"))
        product_qty = int(request.POST.get("product_qty"))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Invalid product or quantity."},
            status=400
        )

    if product_qty < 1:
        return JsonResponse(
            {"error": "Quantity must be at least one."},
            status=400
        )

    if str(product_id) not in cart.cart:
        return JsonResponse(
            {"error": "Product is not in your cart."},
            status=404
        )

    product = get_object_or_404(Product, id=product_id)

    if (
        product.track_inventory
        and product_qty > product.stock_quantity
    ):
        return JsonResponse({
            "error": (
                f"Only {product.stock_quantity} units of "
                f"{product.name} are currently available."
            )
        }, status=400)

    cart.update(product=product_id, quantity=product_qty)

    return JsonResponse({
        "qty": len(cart),
        "product_qty": product_qty,
    })


def checkout(request):
    cart = Cart(request)

    checkout_items, subtotal = get_checkout_items(cart)

    if not checkout_items:
        messages.warning(
            request,
            "Your shopping cart is empty. Add products before checkout."
        )
        return redirect("cart_summary")

    # Prefill details for authenticated customers.
    initial = {}

    if request.user.is_authenticated:
        initial = {
            "customer_name": (
                request.user.get_full_name().strip()
                or request.user.username
            ),
            "email": request.user.email,
        }

        profile = Profile.objects.filter(user=request.user).first()

        if profile:
            initial.update({
                "phone": profile.phone,
                "address1": profile.address1,

                "city": profile.city,
                "county": profile.county,
                "postcode": profile.postcode,
            })

    form = CheckoutForm(
        request.POST or None,
        initial=initial
    )

    if request.method == "POST" and form.is_valid():

        order = None

        # Re-fetch and lock products before checking stock and prices.
        product_ids = [
            item["product"].id
            for item in checkout_items
        ]

        with transaction.atomic():

            locked_products = list(
                Product.objects
                .select_for_update()
                .filter(id__in=product_ids)
                .order_by("id")
            )

            if len(locked_products) != len(product_ids):
                form.add_error(
                    None,
                    "One or more products are no longer available. "
                    "Please review your cart."
                )

            else:
                order_items_data = []
                stock_errors = []
                fresh_subtotal = Decimal("0.00")

                for product in locked_products:

                    quantity = int(
                        cart.cart.get(str(product.id), 0)
                    )

                    if quantity < 1:
                        stock_errors.append(
                            f"{product.name}: invalid quantity."
                        )
                        continue

                    if (
                        product.track_inventory
                        and quantity > product.stock_quantity
                    ):
                        stock_errors.append(
                            f"{product.name}: only "
                            f"{product.stock_quantity} units remain."
                        )
                        continue

                    unit_price = get_product_price(product)
                    line_total = unit_price * quantity

                    order_items_data.append({
                        "product": product,
                        "quantity": quantity,
                        "unit_price": unit_price,
                    })

                    fresh_subtotal += line_total

                if stock_errors:
                    form.add_error(
                        None,
                        "Please review your cart: "
                        + " ".join(stock_errors)
                    )

                elif len(order_items_data) == len(product_ids):

                    # Delivery is confirmed separately for now.
                    delivery_fee = Decimal("0.00")

                    order = Order.objects.create(
                        user=(
                            request.user
                            if request.user.is_authenticated
                            else None
                        ),
                        customer_name=form.cleaned_data["customer_name"],
                        email=form.cleaned_data["email"],
                        phone=form.cleaned_data["phone"],
                        address1=form.cleaned_data["address1"],
                        address2="",
                        city=form.cleaned_data["city"],
                        county=form.cleaned_data["county"],
                        postcode=form.cleaned_data["postcode"],
                        delivery_notes=form.cleaned_data["delivery_notes"],
                        subtotal=fresh_subtotal,
                        delivery_fee=delivery_fee,
                        total=fresh_subtotal,
                        status="PENDING",
                        payment_status="PENDING",
                    )

                    for item_data in order_items_data:

                        product = item_data["product"]
                        quantity = item_data["quantity"]

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            quantity=quantity,
                            unit_price=item_data["unit_price"],
                        )

                        # Deduct tracked stock and record its movement.
                        if product.track_inventory:

                            stock_before = product.stock_quantity
                            stock_after = stock_before - quantity

                            product.stock_quantity = stock_after
                            product.save(
                                update_fields=["stock_quantity"]
                            )

                            StockMovement.objects.create(
                                product=product,
                                movement_type="SALE",
                                quantity_change=-quantity,
                                stock_before=stock_before,
                                stock_after=stock_after,
                                reason=f"Order {order.order_number}",
                                created_by=(
                                    request.user
                                    if request.user.is_authenticated
                                    else None
                                ),
                            )

        if order:
            # Clear the cart only after the transaction succeeds.
            cart.clear()

            # Limit guest and customer confirmation access to this session.
            request.session["last_order_id"] = order.id
            request.session.modified = True

            messages.success(
                request,
                "Your order has been placed successfully."
            )

            return redirect(
                "order_confirmation",
                order_id=order.id
            )

    return render(request, "checkout.html", {
        "form": form,
        "checkout_items": checkout_items,
        "subtotal": subtotal,
        "delivery_fee": Decimal("0.00"),
    })


def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    # Only the session that placed the order can view its confirmation.
    if request.session.get("last_order_id") != order.id:
        raise Http404

    return render(request, "order_confirmation.html", {
        "order": order,
        "order_items": order.items.all(),
    })