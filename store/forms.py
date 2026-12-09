import re
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        max_length=254,
        help_text='Required. Enter a valid email address.',
    )

    class Meta:
        model = User
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email.lower()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class CheckoutForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        strip=True,
        widget=forms.TextInput(attrs={'placeholder': 'Enter full name'}),
    )
    phone = forms.CharField(
        max_length=25,
        strip=True,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 9876543210 or +91 98765 43210'}),
    )
    address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'House no., building, street, landmark'}),
    )
    city = forms.CharField(
        max_length=100,
        strip=True,
        widget=forms.TextInput(attrs={'placeholder': 'City'}),
    )
    state = forms.CharField(
        max_length=100,
        strip=True,
        widget=forms.TextInput(attrs={'placeholder': 'State'}),
    )
    pin_code = forms.CharField(
        max_length=12,
        strip=True,
        widget=forms.TextInput(attrs={'placeholder': '6-digit PIN code'}),
    )

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name', '').strip()
        if len(full_name) < 2:
            raise forms.ValidationError('Please enter your full name.')
        return full_name

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        normalized = re.sub(r'[\s+\-.()]+', '', phone)
        if not normalized.isdigit() or not (10 <= len(normalized) <= 15):
            raise forms.ValidationError('Please enter a valid phone number (10 to 15 digits).')
        return normalized

    def clean_address(self):
        address = self.cleaned_data.get('address', '').strip()
        if len(address) < 5:
            raise forms.ValidationError('Please enter a complete delivery address.')
        return address

    def clean_pin_code(self):
        pin_code = re.sub(r'\s+', '', self.cleaned_data.get('pin_code', '').strip())
        if not re.fullmatch(r'\d{6}', pin_code):
            raise forms.ValidationError('Please enter a valid 6-digit PIN code.')
        return pin_code
