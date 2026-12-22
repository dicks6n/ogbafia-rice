from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import Order, Profile, QuoteRequest, Rice, TradePost, TradeReply


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=False, label="Email (optional)")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["buyer_type", "organisation", "phone", "county"]
        labels = {"buyer_type": "You are a", "organisation": "Business or school name"}


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["buyer_type", "organisation", "contact_name", "phone", "email", "county",
                  "address", "notes", "payment_method", "lpo_number"]
        labels = {"buyer_type": "Buying as", "email": "Email (optional)",
                  "notes": "Delivery notes (optional)", "payment_method": "Payment"}
        help_texts = {"address": "For example: Embu town, behind the main market"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 3}), "payment_method": forms.RadioSelect,
                   "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
                   "contact_name": forms.TextInput(attrs={"autocomplete": "name"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["payment_method"].choices = Order.Payment.choices

    def clean(self):
        data = super().clean()
        if data.get("payment_method") == Order.Payment.LPO:
            if not data.get("lpo_number"):
                self.add_error("lpo_number", "Enter the LPO number, or choose another way to pay.")
            if not data.get("organisation"):
                self.add_error("organisation", "Enter the organisation issuing the LPO.")
        return data


class MpesaForm(forms.Form):
    code = forms.RegexField(r"^[A-Za-z0-9]{10}$", label="M-Pesa code", error_messages={
        "invalid": "The code has 10 letters and numbers. You'll find it at the start of the M-Pesa SMS."})

    def clean_code(self):
        code = self.cleaned_data["code"].upper()
        if Order.objects.filter(mpesa_code=code).exists():
            raise forms.ValidationError("This code is already used on an order.")
        return code


class QuoteForm(forms.ModelForm):
    class Meta:
        model = QuoteRequest
        fields = ["buyer_type", "organisation", "contact_name", "phone", "email", "rice",
                  "quantity_kg", "destination", "schedule", "details"]
        widgets = {"details": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rice"].queryset = Rice.objects.filter(is_active=True)
        self.fields["rice"].empty_label = "Not sure yet, please advise"


class TradePostForm(forms.ModelForm):
    class Meta:
        model = TradePost
        fields = ["kind", "rice", "quantity_kg", "price_per_kg", "county", "details"]
        widgets = {"details": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"details": "Everyone can read this. Leave out your phone number: it is shared "
                                 "only between you and people who reply."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["kind"].choices = [("wanted", "Buy rice"), ("offer", "Sell rice")]
        self.fields["rice"].empty_label = "Any rice"


class TradeReplyForm(forms.ModelForm):
    class Meta:
        model = TradeReply
        fields = ["message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 3})}


def save_registration(user_form, profile_form):
    with transaction.atomic():
        user = user_form.save()
        profile = profile_form.save(commit=False)
        profile.user = user
        profile.save()
    return user
