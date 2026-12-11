from django.shortcuts import render, get_object_or_404
from .cart import Cart
from store.models import Product
from django.http import JsonResponse, response
from django.contrib import messages


def cart_summary(request):
    cart = Cart(request)

    cart_products = cart.get_prods()
    quantities = cart.get_quants()

    for product in cart_products:
        product.cart_quantity = int(
            quantities.get(str(product.id), 0)
        )

        if (
            product.is_sale
            and product.sale_price is not None
            and product.sale_price > 0
        ):
            product.cart_unit_price = product.sale_price
        else:
            product.cart_unit_price = product.price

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

    if request.method == 'POST' and request.POST.get('action') == 'post':

        # Get product ID
        product_id = int(request.POST.get('product_id'))

        # Get product quantity (defaults to 1)
        product_qty = int(request.POST.get('quantity') or 1)

        # Look up product
        product = get_object_or_404(Product, id=product_id)

        # Add product to cart
        cart.add(product=product, quantity=product_qty)

        # Get total cart quantity
        cart_quantity = cart.__len__()

        # Return response
        response = JsonResponse({'qty': cart_quantity})
        messages.success(request, ("Product Added To Cart"))
        return response

def cart_delete(request):
    cart = Cart(request)
    if request.POST.get('action') == 'post':
        #Get stuff
        product_id = int(request.POST.get('product_id'))
        # call delete function in cart
        cart.delete(product=product_id)

        response = JsonResponse({'product':product_id})
        messages.success(request, ("Item Deleted From Shopping Cart"))
        return response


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

    cart.update(product=product_id, quantity=product_qty)

    return JsonResponse({
        "qty": len(cart),
        "product_qty": product_qty
    })
