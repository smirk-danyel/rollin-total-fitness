import uuid
from decimal import Decimal
from urllib.parse import quote

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from store.models import (
    DeliveryZone,
    Order,
    OrderItem,
    Product,
    Profile,
    StockMovement,
)

from .cart import Cart
from .checkout_forms import CheckoutForm


def get_product_price(product):
    """Return the currently applicable product price."""
    if product.is_sale and product.sale_price is not None and product.sale_price > 0:
        return product.sale_price

    return product.price


def get_checkout_items(cart):
    """Build a clean list of products, quantities and totals."""

    products = list(cart.get_prods().select_related("category").order_by("id"))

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

        items.append(
            {
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

        subtotal += line_total

    return items, subtotal


def cart_summary(request):
    cart = Cart(request)

    cart_products = cart.get_prods()
    quantities = cart.get_quants()

    for product in cart_products:
        product.cart_quantity = int(quantities.get(str(product.id), 0))

        product.cart_unit_price = get_product_price(product)

        product.cart_line_total = product.cart_unit_price * product.cart_quantity

    totals = cart.cart_total()

    return render(
        request,
        "cart_summary.html",
        {
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
        },
    )


def cart_add(request):
    cart = Cart(request)

    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse({"error": "Invalid request."}, status=400)

    try:
        product_id = int(request.POST.get("product_id"))
        product_qty = int(request.POST.get("quantity") or 1)
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid product or quantity."}, status=400)

    if product_qty < 1:
        return JsonResponse({"error": "Quantity must be at least one."}, status=400)

    product = get_object_or_404(Product, id=product_id)

    current_quantity = int(cart.cart.get(str(product.id), 0))
    requested_quantity = current_quantity + product_qty

    if product.track_inventory and requested_quantity > product.stock_quantity:
        return JsonResponse(
            {
                "error": (
                    f"Only {product.stock_quantity} units of "
                    f"{product.name} are currently available."
                )
            },
            status=400,
        )

    cart.add(product=product, quantity=product_qty)

    messages.success(request, "Product added to cart.")

    return JsonResponse({"qty": len(cart)})


def cart_delete(request):
    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse({"error": "Invalid request."}, status=400)

    cart = Cart(request)

    try:
        product_id = int(request.POST.get("product_id"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid product."}, status=400)

    cart.delete(product=product_id)

    messages.success(request, "Item removed from shopping cart.", extra_tags="danger")

    return JsonResponse({"product": product_id})


def cart_update(request):
    cart = Cart(request)

    if request.method != "POST" or request.POST.get("action") != "post":
        return JsonResponse({"error": "Invalid request."}, status=400)

    try:
        product_id = int(request.POST.get("product_id"))
        product_qty = int(request.POST.get("product_qty"))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid product or quantity."}, status=400)

    if product_qty < 1:
        return JsonResponse({"error": "Quantity must be at least one."}, status=400)

    if str(product_id) not in cart.cart:
        return JsonResponse({"error": "Product is not in your cart."}, status=404)

    product = get_object_or_404(Product, id=product_id)

    if product.track_inventory and product_qty > product.stock_quantity:
        return JsonResponse(
            {
                "error": (
                    f"Only {product.stock_quantity} units of "
                    f"{product.name} are currently available."
                )
            },
            status=400,
        )

    cart.update(product=product_id, quantity=product_qty)

    return JsonResponse(
        {
            "qty": len(cart),
            "product_qty": product_qty,
        }
    )


def checkout(request):
    cart = Cart(request)
    checkout_items, subtotal = get_checkout_items(cart)

    if not checkout_items:
        messages.warning(
            request, "Your shopping cart is empty. Add products before checkout."
        )
        return redirect("cart_summary")

    # Generate a unique token for this checkout session.
    checkout_token = request.session.get("checkout_token")

    if request.method == "GET" and not checkout_token:
        checkout_token = str(uuid.uuid4())
        request.session["checkout_token"] = checkout_token
        request.session.modified = True

    # Prefill details for authenticated customers.
    initial = {}

    if request.user.is_authenticated:
        initial = {
            "customer_name": (
                request.user.get_full_name().strip() or request.user.username
            ),
            "email": request.user.email,
        }

        profile = Profile.objects.filter(user=request.user).first()

        if profile:
            initial.update(
                {
                    "phone": profile.phone,
                    "address1": profile.address1,
                    "city": profile.city,
                    "county": profile.county,
                    "postcode": profile.postcode,
                }
            )

    form = CheckoutForm(
        request.POST or None,
        initial={
            **initial,
            "checkout_token": checkout_token,
        },
    )

    if request.method == "POST" and form.is_valid():
        submitted_token = form.cleaned_data["checkout_token"]
        submitted_token_text = str(submitted_token)

        # Check whether this submission has already created an order.
        existing_order = Order.objects.filter(checkout_token=submitted_token).first()

        if existing_order:
            belongs_to_session = (
                request.session.get("last_order_id") == existing_order.id
                or request.session.get("checkout_token") == submitted_token_text
            )

            if belongs_to_session:
                request.session["last_order_id"] = existing_order.id
                request.session.pop("checkout_token", None)
                request.session.modified = True

                return redirect(
                    "order_confirmation",
                    order_id=existing_order.id,
                )

            messages.warning(
                request,
                "This checkout submission has already been used. "
                "Please start checkout again.",
            )
            return redirect("checkout")

        # Verify that the token belongs to the current session.
        if submitted_token_text != request.session.get("checkout_token"):
            messages.warning(
                request,
                "Your checkout session has expired. Please try again.",
            )
            return redirect("checkout")

        order = None
        product_ids = [item["product"].id for item in checkout_items]

        try:
            with transaction.atomic():
                # Lock products before checking current prices and availability.
                locked_products = list(
                    Product.objects.select_for_update()
                    .filter(id__in=product_ids)
                    .order_by("id")
                )

                if len(locked_products) != len(product_ids):
                    form.add_error(
                        None,
                        "One or more products are no longer available. "
                        "Please review your cart.",
                    )

                else:
                    order_items_data = []
                    stock_errors = []
                    fresh_subtotal = Decimal("0.00")

                    for product in locked_products:
                        quantity = int(cart.cart.get(str(product.id), 0))

                        if quantity < 1:
                            stock_errors.append(f"{product.name}: invalid quantity.")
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

                        order_items_data.append(
                            {
                                "product": product,
                                "quantity": quantity,
                                "unit_price": unit_price,
                            }
                        )

                        fresh_subtotal += unit_price * quantity

                    if stock_errors:
                        form.add_error(
                            None, "Please review your cart: " + " ".join(stock_errors)
                        )

                    elif len(order_items_data) == len(product_ids):
                        delivery_method = form.cleaned_data["delivery_method"]
                        selected_zone = form.cleaned_data.get("delivery_zone")

                        delivery_zone = None
                        delivery_zone_name = ""
                        delivery_fee = Decimal("0.00")

                        if delivery_method == "DELIVERY":
                            if selected_zone:
                                delivery_zone = (
                                    DeliveryZone.objects.select_for_update()
                                    .filter(
                                        pk=selected_zone.pk,
                                        is_active=True,
                                    )
                                    .first()
                                )

                            if delivery_zone is None:
                                form.add_error(
                                    "delivery_zone",
                                    "This delivery area is no longer available. "
                                    "Please select an active area.",
                                )
                            else:
                                delivery_zone_name = delivery_zone.name
                                delivery_fee = delivery_zone.fee

                        # Create the order only after delivery has been validated.
                        if delivery_method == "PICKUP" or delivery_zone is not None:
                            is_delivery = delivery_method == "DELIVERY"

                            order = Order.objects.create(
                                checkout_token=submitted_token,
                                user=(
                                    request.user
                                    if request.user.is_authenticated
                                    else None
                                ),
                                customer_name=form.cleaned_data["customer_name"],
                                email=form.cleaned_data["email"],
                                phone=form.cleaned_data["phone"],
                                address1=(
                                    form.cleaned_data["address1"] if is_delivery else ""
                                ),
                                address2="",
                                city=(form.cleaned_data["city"] if is_delivery else ""),
                                county=(
                                    form.cleaned_data["county"] if is_delivery else ""
                                ),
                                postcode=(
                                    form.cleaned_data["postcode"] if is_delivery else ""
                                ),
                                delivery_notes=(
                                    form.cleaned_data["delivery_notes"]
                                    if is_delivery
                                    else ""
                                ),
                                delivery_method=delivery_method,
                                delivery_zone=delivery_zone,
                                delivery_zone_name=delivery_zone_name,
                                subtotal=fresh_subtotal,
                                delivery_fee=delivery_fee,
                                total=fresh_subtotal + delivery_fee,
                                status="PENDING",
                                payment_status="PENDING",
                            )

                            for item_data in order_items_data:
                                product = item_data["product"]

                                OrderItem.objects.create(
                                    order=order,
                                    product=product,
                                    product_name=product.name,
                                    quantity=item_data["quantity"],
                                    unit_price=item_data["unit_price"],
                                )

        except IntegrityError:
            # A concurrent request may already have used this unique token.
            existing_order = Order.objects.filter(
                checkout_token=submitted_token
            ).first()

            if existing_order is None:
                raise

            belongs_to_session = (
                request.session.get("last_order_id") == existing_order.id
                or request.session.get("checkout_token") == submitted_token_text
            )

            if not belongs_to_session:
                messages.warning(
                    request,
                    "This checkout submission has already been used.",
                )
                return redirect("checkout")

            request.session["last_order_id"] = existing_order.id
            request.session.pop("checkout_token", None)
            request.session.modified = True

            messages.info(request, "Your order has already been placed.")

            return redirect(
                "order_confirmation",
                order_id=existing_order.id,
            )

        if order:
            # Clear the cart only after the database transaction succeeds.
            cart.clear()

            request.session["last_order_id"] = order.id

            # A future checkout must receive a fresh token.
            request.session.pop("checkout_token", None)
            request.session.modified = True

            messages.success(
                request,
                "Your order has been placed successfully.",
            )

            return redirect(
                "order_confirmation",
                order_id=order.id,
            )

    return render(
        request,
        "checkout.html",
        {
            "form": form,
            "checkout_items": checkout_items,
            "subtotal": subtotal,
            "delivery_fee": Decimal("0.00"),
        },
    )


def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    # Only the session that placed the order can view its confirmation.
    if request.session.get("last_order_id") != order.id:
        raise Http404

    order_items = list(order.items.all())

    # Build the WhatsApp order message.
    message_lines = [
        "Hello Rollin Total Fitness! I'd like to place my order.",
        "",
        f"Order Number: {order.order_number}",
        "",
        "CUSTOMER DETAILS",
        f"Name: {order.customer_name}",
        f"Phone: {order.phone}",
        f"Email: {order.email}",
        "",
        "FULFILMENT DETAILS",
        f"Method: {order.get_delivery_method_display()}",
    ]

    if order.delivery_method == "DELIVERY":
        message_lines.extend(
            [
                f"Delivery Zone: {order.delivery_zone_name}",
                f"Address: {order.address1}",
                f"Town/City: {order.city}",
                f"County: {order.county}",
            ]
        )

        if order.postcode:
            message_lines.append(f"Postcode: {order.postcode}")

        if order.delivery_notes:
            message_lines.append(f"Delivery Instructions: {order.delivery_notes}")

    else:
        message_lines.append("Collection: Customer Pickup")

    message_lines.extend(
        [
            "",
            "ORDER ITEMS",
        ]
    )

    for item in order_items:
        message_lines.append(
            f"- {item.product_name} x {item.quantity} = KSh {item.line_total:,.2f}"
        )

        if item.product.image:
            image_url = request.build_absolute_uri(item.product.image.url)
            message_lines.append(f"Product Image ({item.product_name}): {image_url}")

    message_lines.extend(
        [
            "",
            f"Subtotal: KSh {order.subtotal:,.2f}",
            f"Delivery Fee: KSh {order.delivery_fee:,.2f}",
            f"Total: KSh {order.total:,.2f}",
            "",
            "Please confirm my order and share the payment instructions.",
            "Thank you!",
        ]
    )

    message = "\n".join(message_lines)

    whatsapp_url = "https://wa.me/254729058670?text=" + quote(message, safe="")

    return render(
        request,
        "order_confirmation.html",
        {
            "order": order,
            "order_items": order_items,
            "whatsapp_url": whatsapp_url,
        },
    )
