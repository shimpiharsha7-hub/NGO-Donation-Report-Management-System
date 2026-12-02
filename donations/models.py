import uuid

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Campaign(models.Model):
    """A cause the NGO is raising money for, e.g. 'Flood Relief 2026'."""

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    goal_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def raised_amount(self):
        total = self.donations.filter(status=Donation.Status.PAID).aggregate(t=Sum("amount"))["t"]
        return total or 0

    @property
    def progress_percent(self):
        if not self.goal_amount:
            return 0
        return min(100, int(self.raised_amount * 100 / self.goal_amount))


class Donation(models.Model):
    """One donation attempt. It becomes PAID only after Razorpay's signature is verified."""

    class Status(models.TextChoices):
        CREATED = "created", "Created (payment pending)"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    # Random public ID used in receipt links, so receipts can't be guessed by number.
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    campaign = models.ForeignKey(
        Campaign, on_delete=models.SET_NULL, null=True, blank=True, related_name="donations"
    )
    # The donor's account, if they were logged in when donating (guests can donate too).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="donations",
    )
    donor_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField(blank=True)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CREATED)
    razorpay_order_id = models.CharField(max_length=100, blank=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    receipt_number = models.CharField(max_length=30, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.donor_name} - Rs. {self.amount} ({self.status})"

    def mark_paid(self, payment_id, signature):
        self.status = self.Status.PAID
        self.razorpay_payment_id = payment_id
        self.razorpay_signature = signature
        self.paid_at = timezone.now()
        self.receipt_number = f"NGO-{self.paid_at.year}-{self.pk:05d}"
        self.save()
