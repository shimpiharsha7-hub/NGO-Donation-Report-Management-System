from django.contrib import admin

from .models import Campaign, ContactMessage, Donation


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ("title", "goal_amount", "raised_amount", "progress_percent", "goal_reached", "is_active", "created_at")
    fields = ("title", "description", "goal_amount", "is_active", "impact_update")

    @admin.display(boolean=True, description="Goal reached")
    def goal_reached(self, obj):
        return obj.is_completed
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


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_resolved", "created_at")
    list_filter = ("is_resolved", "created_at")
    search_fields = ("name", "email", "subject", "message")
    list_editable = ("is_resolved",)
    readonly_fields = ("name", "email", "phone", "subject", "message", "created_at")
