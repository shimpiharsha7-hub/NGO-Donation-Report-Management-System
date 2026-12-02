"""
Run with:  python manage.py test
These tests don't contact Razorpay; the order creation is mocked.
"""
import hashlib
import hmac
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Campaign, Donation
from .payments import verify_signature

SECRET = "test_secret"


def sign(order_id, payment_id, secret=SECRET):
    return hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()


@override_settings(RAZORPAY_KEY_ID="rzp_test_dummy", RAZORPAY_KEY_SECRET=SECRET)
class PaymentFlowTests(TestCase):
    def setUp(self):
        self.campaign = Campaign.objects.create(title="Flood Relief", goal_amount=10000)
        self.form_data = {
            "campaign": self.campaign.pk,
            "donor_name": "Asha Patil",
            "email": "asha@example.com",
            "phone": "9876543210",
            "amount": "500",
            "message": "",
        }

    def test_signature_check(self):
        good = sign("order_1", "pay_1")
        self.assertTrue(verify_signature("order_1", "pay_1", good, secret=SECRET))
        self.assertFalse(verify_signature("order_1", "pay_2", good, secret=SECRET))

    @patch("donations.payments.create_order", return_value={"id": "order_ABC", "amount": 50000})
    def test_full_successful_donation(self, _mock):
        response = self.client.post(reverse("donate"), self.form_data)
        self.assertContains(response, "order_ABC")
        donation = Donation.objects.get()
        self.assertEqual(donation.status, Donation.Status.CREATED)

        response = self.client.post(reverse("payment_verify"), {
            "razorpay_order_id": "order_ABC",
            "razorpay_payment_id": "pay_XYZ",
            "razorpay_signature": sign("order_ABC", "pay_XYZ"),
        })
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.Status.PAID)
        self.assertTrue(donation.receipt_number.startswith("NGO-"))
        self.assertRedirects(response, reverse("receipt", args=[donation.public_id]))
        self.assertEqual(self.campaign.raised_amount, 500)

    @patch("donations.payments.create_order", return_value={"id": "order_BAD", "amount": 50000})
    def test_tampered_signature_is_rejected(self, _mock):
        self.client.post(reverse("donate"), self.form_data)
        self.client.post(reverse("payment_verify"), {
            "razorpay_order_id": "order_BAD",
            "razorpay_payment_id": "pay_1",
            "razorpay_signature": "fake",
        })
        self.assertEqual(Donation.objects.get().status, Donation.Status.FAILED)

    def test_invalid_amount_rejected(self):
        data = dict(self.form_data, amount="0")
        response = self.client.post(reverse("donate"), data)
        self.assertContains(response, "Minimum donation")
        self.assertEqual(Donation.objects.count(), 0)

    def test_dashboard_requires_staff(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        User.objects.create_user("admin", password="pass12345", is_staff=True)
        self.client.login(username="admin", password="pass12345")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("export_csv")).status_code, 200)


@override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
class DemoModeTests(TestCase):
    def test_demo_payment_marks_paid(self):
        response = self.client.post(reverse("donate"), {
            "donor_name": "Ravi", "email": "ravi@example.com",
            "phone": "9876543210", "amount": "1000", "message": "",
        })
        self.assertContains(response, "Demo payment mode")
        donation = Donation.objects.get()
        response = self.client.post(reverse("payment_demo"), {"razorpay_order_id": donation.razorpay_order_id})
        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.Status.PAID)
        self.assertRedirects(response, reverse("receipt", args=[donation.public_id]))


class DonorAccountTests(TestCase):
    def test_signup_login_and_my_donations(self):
        response = self.client.post(reverse("signup"), {
            "username": "meera", "first_name": "Meera Joshi", "email": "meera@example.com",
            "password1": "StrongPass#2026", "password2": "StrongPass#2026",
        })
        self.assertRedirects(response, reverse("my_donations"))
        user = User.objects.get(username="meera")
        Donation.objects.create(user=user, donor_name="Meera Joshi", email="meera@example.com",
                                phone="9876543210", amount=750, status=Donation.Status.PAID)
        response = self.client.get(reverse("my_donations"))
        self.assertContains(response, "750")

    def test_my_donations_requires_login(self):
        response = self.client.get(reverse("my_donations"))
        self.assertEqual(response.status_code, 302)
