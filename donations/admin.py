from django.contrib import admin

from .models import Campaign, Donation


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("title", "goal_amount", "raised_amount", "progress_percent", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("title",)


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "donor_name", "user", "amount", "campaign", "status", "created_at")
    list_filter = ("status", "campaign", "created_at")
    search_fields = ("donor_name", "email", "phone", "receipt_number", "razorpay_payment_id")
    date_hierarchy = "created_at"
    readonly_fields = (
        "public_id", "razorpay_order_id", "razorpay_payment_id", "razorpay_signature",
        "receipt_number", "created_at", "paid_at",
    )
