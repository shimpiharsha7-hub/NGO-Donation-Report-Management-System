"""
All Razorpay-related code lives here, so the views stay simple.

Payment flow:
 1. Our server creates an *order* on Razorpay for the amount (create_order).
 2. The browser opens Razorpay Checkout with that order id; the donor pays.
 3. Razorpay returns payment_id + order_id + signature to the browser,
    which posts them back to our server.
 4. We recompute the signature with our secret key (verify_signature).
    Only if it matches do we mark the donation as PAID.
"""
import hashlib
import hmac
import uuid

import razorpay
from django.conf import settings

DEMO_SIGNATURE = "demo-mode"


def is_demo_mode():
    """True when Razorpay keys are missing (or still the xxxx placeholders from .env.example),
    so a simulated payment page is used instead of Razorpay."""
    key, secret = settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET
    return not key or not secret or "xxxx" in key or "xxxx" in secret


def demo_payment_id():
    return "demo_pay_" + uuid.uuid4().hex[:14]


def get_client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_order(donation):
    """Creates a Razorpay order. Razorpay works in paise (Rs. 1 = 100 paise)."""
    amount_paise = int(donation.amount * 100)
    order = get_client().order.create(
        {
            "amount": amount_paise,
            "currency": "INR",
            "receipt": f"donation_{donation.pk}",
            "notes": {"donor": donation.donor_name, "email": donation.email},
        }
    )
    return order  # dict containing "id", "amount", "currency", ...


def verify_signature(order_id, payment_id, signature, secret=None):
    """
    Razorpay signs "order_id|payment_id" with HMAC-SHA256 using our secret key.
    If anyone tampers with the data in the browser, the signature won't match.
    """
    secret = secret if secret is not None else settings.RAZORPAY_KEY_SECRET
    message = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
