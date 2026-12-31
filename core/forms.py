from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import (
    ContentGroup,
    MarketingLead,
    MarketingActivity,
    ProductSettings,
    User,
)


class RoleBasedAuthenticationForm(AuthenticationForm):
    """Keeps default auth behavior; role redirect is handled by the view."""


class BranchLearnerForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
        help_text='Leave blank to keep the current password.',
    )
    password2 = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active', 'content_group']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'content_group': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        self.branch = kwargs.pop('branch', None)
        super().__init__(*args, **kwargs)
        self.fields['content_group'].queryset = ContentGroup.objects.all().order_by('name')
        self.fields['content_group'].required = False
        self.fields['email'].required = False
        if not self.instance.pk:
            self.fields['password1'].required = True
            self.fields['password2'].required = True
            self.fields['password1'].help_text = 'Set a password for this learner.'

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if self.instance.pk and not p1 and not p2:
            return cleaned
        if not p1:
            self.add_error('password1', 'Password is required.')
        if p1 != p2:
            self.add_error('password2', 'Passwords do not match.')
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.LEARNER
        if self.branch is not None:
            user.branch = self.branch
        user.is_staff = False
        user.is_superuser = False
        password = self.cleaned_data.get('password1')
        if password:
            user.set_password(password)
        elif not user.pk:
            user.set_unusable_password()
        if commit:
            user.save()
        return user


class ProductSettingsForm(forms.ModelForm):
    class Meta:
        model = ProductSettings
        fields = [
            'currency',
            'setup_price',
            'renewal_price',
            'tax_mode',
            'gst_percentage',
            'renewal_period_months',
            'renewal_grace_days',
            'invoice_prefix',
        ]
        widgets = {
            'currency': forms.TextInput(attrs={'class': 'form-control'}),
            'setup_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'renewal_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'tax_mode': forms.Select(attrs={'class': 'form-select'}),
            'gst_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'renewal_period_months': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'renewal_grace_days': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'invoice_prefix': forms.TextInput(attrs={'class': 'form-control'}),
        }


class MarketingLeadForm(forms.ModelForm):
    class Meta:
        model = MarketingLead
        fields = [
            'school_name',
            'code',
            'contact_person',
            'contact_email',
            'contact_phone',
            'address',
            'lead_source',
            'owner',
            'status',
            'next_follow_up_at',
            'notes',
        ]
        widgets = {
            'school_name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'lead_source': forms.TextInput(attrs={'class': 'form-control'}),
            'owner': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'next_follow_up_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['owner'].queryset = User.objects.filter(
            role__in=[User.Role.MARKETING, User.Role.SUPER_ADMIN]
        ).order_by('username')


class MarketingActivityForm(forms.ModelForm):
    class Meta:
        model = MarketingActivity
        fields = ['channel', 'outcome', 'notes', 'next_follow_up_at']
        widgets = {
            'channel': forms.Select(attrs={'class': 'form-select'}),
            'outcome': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'next_follow_up_at': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
        }


class SchoolEnquiryForm(forms.Form):
    school_name = forms.CharField(
        label='School or organization name',
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Example School'}),
    )
    contact_person = forms.CharField(
        label='Contact person',
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full name'}),
    )
    contact_email = forms.EmailField(
        label='Email address',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'principal@school.com'}),
    )
    contact_phone = forms.CharField(
        label='Phone number',
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 ...'}),
    )
    address = forms.CharField(
        label='School address',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
    )
    expected_learners = forms.CharField(
        label='Approximate number of learners',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'For example: 250'}),
    )
    message = forms.CharField(
        label='How can we help?',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
    )
    website = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
    )
