import uuid
from decimal import Decimal
from urllib.parse import unquote

from django.test import TestCase
from django.urls import reverse

from store.models import Category, DeliveryZone, Order, OrderItem, Product


class CheckoutReliabilityTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Supplements")

        self.delivery_zone = DeliveryZone.objects.create(
            name="Eldoret Central",
            areas_covered="Eldoret CBD",
            fee=Decimal("250.00"),
            is_active=True,
        )

        self.product = Product.objects.create(
            name="Test Creatine",
            price=Decimal("1200.00"),
            category=self.category,
            description="Test supplement",
            image="uploads/test-creatine.jpg",
            track_inventory=True,
            stock_quantity=5,
        )

        self.checkout_url = reverse("checkout")

    def add_product_to_cart(self, quantity=1):
        session = self.client.session
        session["session_key"] = {str(self.product.id): quantity}
        session.save()

    def start_checkout(self):
        self.add_product_to_cart()

        response = self.client.get(self.checkout_url)

        self.assertEqual(response.status_code, 200)

        token = self.client.session.get("checkout_token")

        self.assertIsNotNone(token)

        # Verify that Django generated a valid UUID.
        uuid.UUID(token)

        return token

    def checkout_payload(self, token):
        return {
            "checkout_token": token,
            "customer_name": "Test Customer",
            "email": "customer@example.com",
            "phone": "0712345678",
            "address1": "House 1, Test Street",
            "city": "Eldoret",
            "county": "Uasin Gishu",
            "postcode": "30100",
            "delivery_notes": "Call on arrival",
            "delivery_method": "DELIVERY",
            "delivery_zone": str(self.delivery_zone.pk),
        }

    def test_checkout_get_generates_unique_token(self):
        token = self.start_checkout()

        self.assertTrue(token)
        self.assertEqual(Order.objects.count(), 0)

    def test_successful_checkout_creates_pending_order(self):
        token = self.start_checkout()

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(token),
        )

        order = Order.objects.get()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            reverse("order_confirmation", args=[order.id]),
        )

        self.assertEqual(order.status, "PENDING")
        self.assertEqual(order.payment_status, "PENDING")
        self.assertEqual(order.total, Decimal("1450.00"))
        self.assertEqual(order.delivery_fee, Decimal("250.00"))
        self.assertEqual(order.delivery_method, "DELIVERY")
        self.assertEqual(order.delivery_zone_name, "Eldoret Central")
        self.assertEqual(order.checkout_token, uuid.UUID(token))

        order_item = OrderItem.objects.get(order=order)

        self.assertEqual(order_item.product, self.product)
        self.assertEqual(order_item.quantity, 1)
        self.assertEqual(order_item.unit_price, Decimal("1200.00"))

        # Inventory is deducted only when staff confirms the order.
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

        # Cart is cleared after successful order creation.
        session = self.client.session
        self.assertEqual(session.get("session_key"), {})
        self.assertNotIn("checkout_token", session)
        self.assertEqual(session.get("last_order_id"), order.id)

        confirmation_response = self.client.get(
            reverse("order_confirmation", args=[order.id])
        )

        self.assertEqual(confirmation_response.status_code, 200)
        self.assertContains(confirmation_response, "Home Delivery")
        self.assertContains(confirmation_response, "Eldoret Central")
        self.assertContains(confirmation_response, "KSh 250.00")

        whatsapp_message = unquote(
            confirmation_response.context["whatsapp_url"].split("?text=", 1)[1]
        )

        self.assertIn("Method: Home Delivery", whatsapp_message)
        self.assertIn("Delivery Zone: Eldoret Central", whatsapp_message)
        self.assertIn("Delivery Fee: KSh 250.00", whatsapp_message)
        self.assertIn("Total: KSh 1,450.00", whatsapp_message)

    def test_repeated_submission_does_not_create_duplicate_order(self):
        token = self.start_checkout()
        payload = self.checkout_payload(token)

        first_response = self.client.post(self.checkout_url, payload)

        self.assertEqual(first_response.status_code, 302)

        order = Order.objects.get()

        # Simulate a second request arriving with the same token
        # while the original cart contents are still available.
        self.add_product_to_cart()

        second_response = self.client.post(self.checkout_url, payload)

        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(
            second_response.url,
            reverse("order_confirmation", args=[order.id]),
        )

        self.assertEqual(Order.objects.count(), 1)

    def test_invalid_checkout_token_is_rejected(self):
        valid_token = self.start_checkout()
        invalid_token = str(uuid.uuid4())

        self.assertNotEqual(valid_token, invalid_token)

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(invalid_token),
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, self.checkout_url)
        self.assertEqual(Order.objects.count(), 0)

        # The original cart must remain available.
        session = self.client.session
        self.assertEqual(
            session.get("session_key"),
            {str(self.product.id): 1},
        )

    def test_insufficient_stock_prevents_order_creation(self):
        self.product.stock_quantity = 0
        self.product.save(update_fields=["stock_quantity"])

        token = self.start_checkout()

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(token),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

        self.assertTrue(response.context["form"].non_field_errors())

        # Cart and token remain available so the customer can retry.
        session = self.client.session
        self.assertEqual(
            session.get("session_key"),
            {str(self.product.id): 1},
        )
        self.assertEqual(session.get("checkout_token"), token)

    def test_checkout_uses_current_database_price(self):
        token = self.start_checkout()

        # Change the price after the checkout page was loaded.
        self.product.price = Decimal("1350.00")
        self.product.save(update_fields=["price"])

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(token),
        )

        self.assertEqual(response.status_code, 302)

        order = Order.objects.get()

        self.assertEqual(order.subtotal, Decimal("1350.00"))
        self.assertEqual(order.delivery_fee, Decimal("250.00"))
        self.assertEqual(order.total, Decimal("1600.00"))
        self.assertEqual(order.delivery_zone_name, "Eldoret Central")

        order_item = OrderItem.objects.get(order=order)
        self.assertEqual(
            order_item.unit_price,
            Decimal("1350.00"),
        )

    def test_pickup_checkout_has_no_delivery_fee(self):
        token = self.start_checkout()
        payload = self.checkout_payload(token)

        payload.update(
            {
                "delivery_method": "PICKUP",
                "delivery_zone": "",
            }
        )

        response = self.client.post(self.checkout_url, payload)

        self.assertEqual(response.status_code, 302)

        order = Order.objects.get()

        self.assertEqual(order.delivery_method, "PICKUP")
        self.assertIsNone(order.delivery_zone)
        self.assertEqual(order.delivery_zone_name, "")
        self.assertEqual(order.delivery_fee, Decimal("0.00"))
        self.assertEqual(order.subtotal, Decimal("1200.00"))
        self.assertEqual(order.total, Decimal("1200.00"))

        # Pickup orders should not retain delivery address details.
        self.assertEqual(order.address1, "")
        self.assertEqual(order.city, "")
        self.assertEqual(order.county, "")

        confirmation_response = self.client.get(
            reverse("order_confirmation", args=[order.id])
        )

        self.assertEqual(confirmation_response.status_code, 200)
        self.assertContains(confirmation_response, "Customer Pickup")
        self.assertContains(confirmation_response, "No delivery charge applies")

        whatsapp_message = unquote(
            confirmation_response.context["whatsapp_url"].split("?text=", 1)[1]
        )

        self.assertIn("Method: Customer Pickup", whatsapp_message)
        self.assertIn("Collection: Customer Pickup", whatsapp_message)
        self.assertIn("Delivery Fee: KSh 0.00", whatsapp_message)
        self.assertIn("Total: KSh 1,200.00", whatsapp_message)
        self.assertNotIn("Address:", whatsapp_message)

    def test_inactive_delivery_zone_cannot_be_used(self):
        token = self.start_checkout()

        # Simulate the zone being deactivated before checkout submission.
        self.delivery_zone.is_active = False
        self.delivery_zone.save(update_fields=["is_active"])

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(token),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

        self.assertTrue(response.context["form"].errors)

        # The customer's cart and checkout session should remain available.
        session = self.client.session

        self.assertEqual(
            session.get("session_key"),
            {str(self.product.id): 1},
        )
        self.assertEqual(session.get("checkout_token"), token)

    def test_whatsapp_message_includes_all_product_images(self):
        second_product = Product.objects.create(
            name="Test Protein",
            price=Decimal("2500.00"),
            category=self.category,
            image="uploads/product/test-protein.jpg",
        )

        order = Order.objects.create(
            customer_name="Test Customer",
            email="customer@example.com",
            phone="0712345678",
            address1="Test Street",
            city="Eldoret",
            county="Uasin Gishu",
            subtotal=Decimal("3700.00"),
            delivery_fee=Decimal("0.00"),
            total=Decimal("3700.00"),
            status="PENDING",
            payment_status="PENDING",
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            quantity=1,
            unit_price=Decimal("1200.00"),
        )

        OrderItem.objects.create(
            order=order,
            product=second_product,
            product_name=second_product.name,
            quantity=1,
            unit_price=Decimal("2500.00"),
        )

        session = self.client.session
        session["last_order_id"] = order.id
        session.save()

        response = self.client.get(reverse("order_confirmation", args=[order.id]))

        self.assertEqual(response.status_code, 200)

        whatsapp_message = unquote(
            response.context["whatsapp_url"].split("?text=", 1)[1]
        )

        self.assertIn("Product Image (Test Creatine):", whatsapp_message)
        self.assertIn("Product Image (Test Protein):", whatsapp_message)
        self.assertIn("test-creatine.jpg", whatsapp_message)
        self.assertIn("test-protein.jpg", whatsapp_message)
