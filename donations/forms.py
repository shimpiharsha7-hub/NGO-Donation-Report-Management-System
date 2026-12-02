from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Campaign, Donation


class SignUpForm(UserCreationForm):
    """Donor registration: username, full name, email and password."""

    first_name = forms.CharField(label="Full name", max_length=150)
    email = forms.EmailField(label="Email")

    class Meta:
        model = User
        fields = ["username", "first_name", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class DonationForm(forms.ModelForm):
    class Meta:
        model = Donation
        fields = ["campaign", "donor_name", "email", "phone", "amount", "message"]
        labels = {
            "campaign": "Donate towards",
            "donor_name": "Full name",
            "amount": "Amount (Rs.)",
            "message": "Message (optional)",
        }
        widgets = {"message": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["campaign"].queryset = Campaign.objects.filter(is_active=True)
        self.fields["campaign"].empty_label = "General fund"
        self.fields["campaign"].required = False

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount < 1:
            raise forms.ValidationError("Minimum donation is Rs. 1.")
        if amount > 500000:
            raise forms.ValidationError("Maximum donation online is Rs. 5,00,000.")
        return amount

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip().replace(" ", "")
        digits = phone[-10:]
        if not digits.isdigit() or len(digits) != 10:
            raise forms.ValidationError("Enter a valid 10-digit mobile number.")
        return phone


class ReportFilterForm(forms.Form):
    """Filters used on the admin dashboard and CSV export."""

    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    campaign = forms.ModelChoiceField(
        queryset=Campaign.objects.all(), required=False, empty_label="All campaigns"
    )
    status = forms.ChoiceField(
        choices=[("", "All statuses")] + list(Donation.Status.choices), required=False
    )
