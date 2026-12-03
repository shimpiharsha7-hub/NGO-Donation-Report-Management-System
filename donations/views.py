import csv
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.staticfiles import finders
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import payments, pdf, site_content
from .forms import ContactForm, DonationForm, ReportFilterForm, SignUpForm
from .models import Campaign, Donation


# ---------------------------------------------------------------- public pages

def _site_stats():
    paid = Donation.objects.filter(status=Donation.Status.PAID)
    return {
        "total": paid.aggregate(t=Sum("amount"))["t"] or 0,
        "donors": paid.values("email").distinct().count(),
        "donations": paid.count(),
    }


def _split_campaigns():
    """Active campaigns split into (still raising, goal reached)."""
    campaigns = list(Campaign.objects.filter(is_active=True))
    open_ = [c for c in campaigns if not c.is_completed]
    done = [c for c in campaigns if c.is_completed]
    return open_, done


def home(request):
    open_campaigns, completed = _split_campaigns()
    return render(request, "donations/home.html", {
        "campaigns": open_campaigns,
        "completed_campaigns": completed,
        "stats": _site_stats(),
    })


def about(request):
    open_campaigns, completed = _split_campaigns()
    gallery = [
        {"path": path if finders.find(path) else None, "icon": icon, "caption": caption}
        for path, icon, caption in site_content.GALLERY
    ]
    team = [
        {"name": n, "role": r, "bio": b, "initials": "".join(w[0] for w in n.split()[:2])}
        for n, r, b in site_content.TEAM
    ]
    return render(request, "donations/about.html", {
        "content": site_content,
        "campaigns": open_campaigns + completed,
        "gallery": gallery,
        "team": team,
        "stats": _site_stats(),
    })


def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you! Your message has been sent. We will reply within 2 working days.")
            return redirect("contact")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {"name": request.user.get_full_name() or request.user.username,
                       "email": request.user.email}
        form = ContactForm(initial=initial)
    return render(request, "donations/contact.html", {"form": form, "contact": site_content.CONTACT})


def donate(request):
    """Step 1: show the form. On submit, save the donation and create a Razorpay order."""
    initial = {}
    if request.GET.get("campaign"):
        initial["campaign"] = request.GET["campaign"]
    if request.user.is_authenticated:  # pre-fill details for logged-in donors
        initial["donor_name"] = request.user.get_full_name() or request.user.username
        initial["email"] = request.user.email

    if request.method == "POST":
        form = DonationForm(request.POST)
        if form.is_valid():
            donation = form.save(commit=False)  # status = CREATED
            if request.user.is_authenticated:
                donation.user = request.user  # link donation to the donor's account
            donation.save()

            # DEMO MODE: no Razorpay keys configured -> show a simulated payment page.
            if payments.is_demo_mode():
                donation.razorpay_order_id = f"demo_order_{donation.pk}"
                donation.save()
                return render(request, "donations/demo_checkout.html", {"donation": donation})

            try:
                order = payments.create_order(donation)
            except Exception as exc:  # network error, wrong keys, etc.
                donation.status = Donation.Status.FAILED
                donation.save()
                messages.error(request, f"Could not start payment: {exc}")
                return redirect("donate")

            donation.razorpay_order_id = order["id"]
            donation.save()
            return render(
                request,
                "donations/checkout.html",
                {
                    "donation": donation,
                    "order": order,
                    "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                },
            )
    else:
        form = DonationForm(initial=initial)

    return render(request, "donations/donate.html", {"form": form})


@require_POST
def payment_verify(request):
    """Step 2: Razorpay Checkout posts here after a successful payment."""
    order_id = request.POST.get("razorpay_order_id", "")
    payment_id = request.POST.get("razorpay_payment_id", "")
    signature = request.POST.get("razorpay_signature", "")

    donation = get_object_or_404(Donation, razorpay_order_id=order_id)

    if donation.status == Donation.Status.PAID:  # page refreshed / double submit
        return redirect("receipt", public_id=donation.public_id)

    if payments.verify_signature(order_id, payment_id, signature):
        donation.mark_paid(payment_id, signature)
        messages.success(request, "Thank you! Your donation was received.")
        return redirect("receipt", public_id=donation.public_id)

    donation.status = Donation.Status.FAILED
    donation.save()
    messages.error(request, "Payment verification failed. If money was deducted, contact us.")
    return redirect("payment_failed")


@require_POST
def payment_demo(request):
    """DEMO MODE only: simulates a successful payment (used when no Razorpay keys are set)."""
    if not payments.is_demo_mode():
        return redirect("payment_failed")
    order_id = request.POST.get("razorpay_order_id", "")
    donation = get_object_or_404(Donation, razorpay_order_id=order_id)
    if donation.status != Donation.Status.PAID:
        donation.mark_paid(payments.demo_payment_id(), payments.DEMO_SIGNATURE)
        messages.success(request, "Thank you! Your donation was received.")
    return redirect("receipt", public_id=donation.public_id)


@require_POST
def payment_cancel(request):
    """Called when the donor closes the popup or the payment fails."""
    order_id = request.POST.get("razorpay_order_id", "")
    Donation.objects.filter(
        razorpay_order_id=order_id, status=Donation.Status.CREATED
    ).update(status=Donation.Status.FAILED)
    return redirect("payment_failed")


def payment_failed(request):
    return render(request, "donations/failed.html")


def receipt(request, public_id):
    donation = get_object_or_404(Donation, public_id=public_id, status=Donation.Status.PAID)
    return render(request, "donations/receipt.html", {"d": donation})


def receipt_download(request, public_id):
    """Downloads the receipt as a PDF file."""
    donation = get_object_or_404(Donation, public_id=public_id, status=Donation.Status.PAID)
    response = HttpResponse(pdf.receipt_pdf(donation), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="receipt_{donation.receipt_number}.pdf"'
    return response


# ------------------------------------------------------------ donor accounts

def signup(request):
    """Donor registration. The new account is logged in straight away."""
    if request.user.is_authenticated:
        return redirect("my_donations")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.first_name}! Your account is ready.")
            return redirect("my_donations")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def after_login(request):
    """Staff go to the reports dashboard; donors go to their own donations."""
    return redirect("dashboard" if request.user.is_staff else "my_donations")


@login_required
def my_donations(request):
    """Donor dashboard: profile, totals, every donation and download options."""
    donations = request.user.donations.select_related("campaign")
    paid = donations.filter(status=Donation.Status.PAID)
    summary = {
        "total": paid.aggregate(t=Sum("amount"))["t"] or 0,
        "count": paid.count(),
        "campaigns": paid.values("campaign").distinct().count(),
        "failed": donations.filter(status=Donation.Status.FAILED).count(),
        "last": paid.first(),
    }
    # Campaigns this donor supported, with their current progress / impact update.
    supported = Campaign.objects.filter(
        donations__user=request.user, donations__status=Donation.Status.PAID
    ).distinct()
    return render(request, "donations/my_donations.html", {
        "donations": donations, "summary": summary, "supported": supported,
    })


@login_required
def my_donations_csv(request):
    donations = request.user.donations.select_related("campaign")
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="my_donations.csv"'
    writer = csv.writer(response)
    writer.writerow(["Receipt No", "Date", "Campaign", "Amount (Rs.)", "Status", "Payment ID", "Message"])
    for d in donations:
        writer.writerow([
            d.receipt_number, d.created_at.strftime("%d-%m-%Y %H:%M"),
            d.campaign.title if d.campaign else "General fund",
            d.amount, d.get_status_display(), d.razorpay_payment_id, d.message,
        ])
    return response


@login_required
def my_donations_pdf(request):
    donations = list(request.user.donations.select_related("campaign"))
    response = HttpResponse(pdf.statement_pdf(request.user, donations), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="donation_statement.pdf"'
    return response


# ------------------------------------------------------- admin reports section

def _filtered_donations(request):
    form = ReportFilterForm(request.GET or None)
    qs = Donation.objects.select_related("campaign")
    if form.is_valid():
        cd = form.cleaned_data
        if cd["start_date"]:
            qs = qs.filter(created_at__date__gte=cd["start_date"])
        if cd["end_date"]:
            qs = qs.filter(created_at__date__lte=cd["end_date"])
        if cd["campaign"]:
            qs = qs.filter(campaign=cd["campaign"])
        if cd["status"]:
            qs = qs.filter(status=cd["status"])
    return form, qs


@staff_member_required(login_url="login")
def dashboard(request):
    form, qs = _filtered_donations(request)
    paid = qs.filter(status=Donation.Status.PAID)

    total = paid.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    count = paid.count()
    summary = {
        "total": total,
        "count": count,
        "average": (total / count) if count else 0,
        "donors": paid.values("email").distinct().count(),
        "failed": qs.filter(status=Donation.Status.FAILED).count(),
        "pending": qs.filter(status=Donation.Status.CREATED).count(),
    }

    by_campaign = (
        paid.values("campaign__title")
        .annotate(total=Sum("amount"), count=Count("id"))
        .order_by("-total")
    )
    by_month = (
        paid.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("amount"), count=Count("id"))
        .order_by("-month")
    )

    context = {
        "form": form,
        "summary": summary,
        "by_campaign": by_campaign,
        "by_month": by_month,
        "donations": qs[:100],
        "query_string": request.GET.urlencode(),
    }
    return render(request, "donations/dashboard.html", context)


@staff_member_required(login_url="login")
def export_csv(request):
    _, qs = _filtered_donations(request)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="donations_report.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Receipt No", "Date", "Donor", "Email", "Phone", "Campaign",
        "Amount (Rs.)", "Status", "Razorpay Payment ID",
    ])
    for d in qs:
        writer.writerow([
            d.receipt_number,
            d.created_at.strftime("%d-%m-%Y %H:%M"),
            d.donor_name,
            d.email,
            d.phone,
            d.campaign.title if d.campaign else "General fund",
            d.amount,
            d.get_status_display(),
            d.razorpay_payment_id,
        ])
    return response
