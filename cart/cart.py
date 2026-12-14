from store.models import Product


class Cart:
    def __init__(self, request):
        self.session = request.session

        cart = self.session.get('session_key')

        if 'session_key' not in self.session:
            cart = self.session['session_key'] = {}

        self.cart = cart

    def add(self, product, quantity):
        product_id = str(product.id)
        product_qty = int(quantity)

        if product_id in self.cart:
            self.cart[product_id] += product_qty
        else:
            self.cart[product_id] = product_qty

        self.session['session_key'] = self.cart
        self.session.modified = True

    def cart_total(self):
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)

        total = 0

        for product in products:
            quantity = int(self.cart.get(str(product.id), 0))

            if (
                product.is_sale
                and product.sale_price is not None
                and product.sale_price > 0
            ):
                price = product.sale_price
            else:
                price = product.price

            total += price * quantity

        return total

    def __len__(self):
        return sum(int(quantity) for quantity in self.cart.values())

    def get_prods(self):
        product_ids = self.cart.keys()
        return Product.objects.filter(id__in=product_ids)

    def get_quants(self):
        return self.cart

    def update(self, product, quantity):
        product_id = str(product)
        product_qty = int(quantity)

        self.cart[product_id] = product_qty

        self.session['session_key'] = self.cart
        self.session.modified = True

        return self.cart

    def delete(self, product):
        product_id = str(product)

        if product_id in self.cart:
            del self.cart[product_id]

        self.session['session_key'] = self.cart
        self.session.modified = True

    def clear(self):
        self.cart = {}
        self.session['session_key'] = {}
        self.session.modified = True