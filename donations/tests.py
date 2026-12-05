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


class AboutContactAndDownloadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("meera", password="StrongPass#2026",
                                             first_name="Meera Joshi", email="meera@example.com")
        self.campaign = Campaign.objects.create(title="Winter Blanket Drive", goal_amount=500)

    def _paid(self, amount, user=None):
        d = Donation.objects.create(user=user, campaign=self.campaign, donor_name="Meera Joshi",
                                    email="meera@example.com", phone="9876543210", amount=amount)
        d.mark_paid("pay_test_1", "demo-mode")
        return d

    def test_about_and_contact_pages_load(self):
        self.assertContains(self.client.get(reverse("about")), "Winter Blanket Drive")
        self.assertContains(self.client.get(reverse("contact")), "Send a message")

    def test_contact_message_is_saved(self):
        from .models import ContactMessage
        response = self.client.post(reverse("contact"), {
            "name": "Ravi", "email": "ravi@example.com", "phone": "",
            "subject": "Volunteering", "message": "I want to volunteer.",
        })
        self.assertRedirects(response, reverse("contact"))
        self.assertEqual(ContactMessage.objects.get().subject, "Volunteering")

    def test_completed_campaign_stops_accepting_donations(self):
        self._paid(500)
        self.assertTrue(self.campaign.is_completed)
        response = self.client.post(reverse("donate"), {
            "campaign": self.campaign.pk, "donor_name": "Ravi", "email": "ravi@example.com",
            "phone": "9876543210", "amount": "100", "message": "",
        })
        self.assertContains(response, "reached its goal")
        self.assertEqual(Donation.objects.count(), 1)
        self.assertContains(self.client.get(reverse("home")), "Goal reached")

    def test_donation_cannot_exceed_remaining_amount(self):
        self._paid(400)  # goal 500 -> only 100 still needed
        response = self.client.post(reverse("donate"), {
            "campaign": self.campaign.pk, "donor_name": "Ravi", "email": "ravi@example.com",
            "phone": "9876543210", "amount": "300", "message": "",
        })
        self.assertContains(response, "needs only Rs. 100 more")
        self.assertEqual(Donation.objects.count(), 1)  # nothing new was saved

    def test_receipt_and_statement_downloads(self):
        d = self._paid(250, user=self.user)
        response = self.client.get(reverse("receipt_download", args=[d.public_id]))
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

        self.client.login(username="meera", password="StrongPass#2026")
        self.assertContains(self.client.get(reverse("my_donations")), "Statement (PDF)")
        pdf_resp = self.client.get(reverse("my_donations_pdf"))
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))
        csv_resp = self.client.get(reverse("my_donations_csv"))
        self.assertIn(b"Winter Blanket Drive", csv_resp.content)
