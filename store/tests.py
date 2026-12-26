from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Profile


class ProfileViewSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="customer_one",
            email="customer1@example.com",
            password="StrongPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="customer_two",
            email="customer2@example.com",
            password="StrongPassword123!",
        )

    # ---------------------------------------
    # AUTHENTICATION TESTS
    # ---------------------------------------

    def test_update_info_requires_login(self):
        url = reverse("update_info", args=[self.user.pk])

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))

    def test_update_user_requires_login(self):
        url = reverse("update_user", args=[self.user.pk])

        response = self.client.get(url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))

    # ---------------------------------------
    # PROFILE OWNERSHIP TESTS
    # ---------------------------------------

    def test_user_cannot_access_another_users_info(self):
        self.client.force_login(self.user)

        url = reverse("update_info", args=[self.other_user.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_access_another_users_account(self):
        self.client.force_login(self.user)

        url = reverse("update_user", args=[self.other_user.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    # ---------------------------------------
    # HTTP METHOD TESTS
    # ---------------------------------------

    def test_update_info_rejects_put_requests(self):
        self.client.force_login(self.user)

        url = reverse("update_info", args=[self.user.pk])
        response = self.client.put(url)

        self.assertEqual(response.status_code, 405)

    def test_update_user_rejects_put_requests(self):
        self.client.force_login(self.user)

        url = reverse("update_user", args=[self.user.pk])
        response = self.client.put(url)

        self.assertEqual(response.status_code, 405)

    # ---------------------------------------
    # PROFILE RECOVERY TEST
    # ---------------------------------------

    def test_missing_profile_is_created_automatically(self):
        self.client.force_login(self.user)

        Profile.objects.filter(user=self.user).delete()

        url = reverse("update_info", args=[self.user.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTrue(Profile.objects.filter(user=self.user).exists())

    # ---------------------------------------
    # PROFILE UPDATE TESTS
    # ---------------------------------------

    def test_user_can_update_own_profile(self):
        self.client.force_login(self.user)

        url = reverse("update_info", args=[self.user.pk])

        response = self.client.post(
            url,
            {
                "phone": "0712345678",
                "address1": "Test Street",
                "address2": "Apartment 2",
                "city": "Eldoret",
                "county": "Uasin Gishu",
                "postcode": "30100",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        profile = Profile.objects.get(user=self.user)

        self.assertEqual(profile.phone, "0712345678")
        self.assertEqual(profile.city, "Eldoret")
        self.assertEqual(profile.county, "Uasin Gishu")

    def test_user_can_update_own_account(self):
        self.client.force_login(self.user)

        url = reverse("update_user", args=[self.user.pk])

        response = self.client.post(
            url,
            {
                "username": "customer_one_updated",
                "first_name": "Daniel",
                "last_name": "Customer",
                "email": "updated@example.com",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "customer_one_updated")

        self.assertEqual(self.user.first_name, "Daniel")

        self.assertEqual(self.user.email, "updated@example.com")


class LogoutSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="logout_customer", password="StrongPassword123!"
        )

    def test_logout_rejects_get_requests(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_post_logs_user_out(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("logout"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)


# Create your tests here.
