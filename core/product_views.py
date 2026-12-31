import csv
import hashlib
import hmac
import secrets
from datetime import timedelta
from decimal import Decimal

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Sum, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .decorators import marketing_required, super_admin_required
from .forms import (
    MarketingActivityForm,
    MarketingLeadForm,
    ProductSettingsForm,
    SchoolEnquiryForm,
)
from .models import (
    AccountInvitation,
    Branch,
    MarketingActivity,
    MarketingLead,
    Payment,
    ProductAuditLog,
    ProductSettings,
    SchoolSubscription,
    User,
)


def _audit(actor, action, obj, details=None):
    ProductAuditLog.objects.create(
        actor=actor,
        action=action,
        object_type=obj.__class__.__name__,
        object_id=str(getattr(obj, 'pk', '')),
        details=details or {},
    )


def _tax_breakdown(product_settings, base_amount):
    base_amount = Decimal(base_amount)
    tax = Decimal('0')
    if product_settings.tax_mode == 'tax_inclusive' and product_settings.gst_percentage:
        rate = product_settings.gst_percentage / Decimal('100')
        gross = base_amount
        base = base_amount / (Decimal('1') + rate)
        tax = gross - base
        return base, tax, gross
    if product_settings.tax_mode == 'tax_exclusive' and product_settings.gst_percentage:
        tax = base_amount * product_settings.gst_percentage / Decimal('100')
    gross = base_amount + tax
    return base_amount, tax, gross


def _add_months(value, months):
    year = value.year + (value.month - 1 + months) // 12
    month = (value.month - 1 + months) % 12 + 1
    try:
        return value.replace(year=year, month=month)
    except ValueError:
        return value.replace(year=year, month=month, day=28)


def school_enquiry(request):
    if request.method == 'POST':
        form = SchoolEnquiryForm(request.POST)
        if form.is_valid():
            if form.cleaned_data.get('website'):
                return JsonResponse({'saved': False}, status=400)

            school_name = form.cleaned_data['school_name'].strip()
            base_code = slugify(school_name)[:70] or 'school-enquiry'
            code = base_code
            suffix = 1
            while MarketingLead.objects.filter(code=code).exists():
                code = f'{base_code}-{suffix}'
                suffix += 1

            details = []
            if form.cleaned_data.get('expected_learners'):
                details.append(f"Approximate learners: {form.cleaned_data['expected_learners']}")
            if form.cleaned_data.get('message'):
                details.append(form.cleaned_data['message'])

            lead = MarketingLead.objects.create(
                school_name=school_name,
                code=code,
                contact_person=form.cleaned_data['contact_person'].strip(),
                contact_email=form.cleaned_data['contact_email'].strip(),
                contact_phone=form.cleaned_data['contact_phone'].strip(),
                address=form.cleaned_data.get('address', '').strip(),
                lead_source='Website enquiry',
                status=MarketingLead.Status.APPROACHED,
                notes='\n'.join(details),
            )
            _audit(None, 'submitted_public_enquiry', lead, {
                'lead_source': 'Website enquiry',
            })

            if settings.CONTACT_FORM_RECIPIENT:
                send_mail(
                    subject=f'New WordRoots school enquiry: {school_name}',
                    message=(
                        f'School: {school_name}\n'
                        f'Contact: {lead.contact_person}\n'
                        f'Email: {lead.contact_email}\n'
                        f'Phone: {lead.contact_phone}\n'
                        f'Address: {lead.address or "-"}\n\n'
                        f'{lead.notes}'
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER,
                    recipient_list=[settings.CONTACT_FORM_RECIPIENT],
                    fail_silently=True,
                )
            return render(request, 'product/enquiry_success.html', {'lead': lead})
    else:
        form = SchoolEnquiryForm()
    return render(request, 'product/enquiry.html', {'form': form})


@marketing_required
def product_dashboard(request):
    is_marketing = request.user.role == User.Role.MARKETING
    leads = MarketingLead.objects.select_related('owner', 'branch')
    if is_marketing:
        leads = leads.filter(Q(owner=request.user) | Q(owner__isnull=True))
    payments = Payment.objects.select_related('lead', 'branch')
    if is_marketing:
        payments = payments.filter(lead__owner=request.user)
    subscriptions = SchoolSubscription.objects.select_related('branch')
    now = timezone.now()
    renewal_window = now + timedelta(days=30)

    context = {
        'active_nav': 'dashboard',
        'is_marketing': is_marketing,
        'total_schools': (
            leads.exclude(branch__isnull=True).values('branch').distinct().count()
            if is_marketing else Branch.objects.count()
        ),
        'active_schools': (
            subscriptions.filter(branch__marketing_leads__owner=request.user).distinct().filter(status=SchoolSubscription.Status.ACTIVE).count()
            if is_marketing else subscriptions.filter(status=SchoolSubscription.Status.ACTIVE).count()
        ),
        'expired_schools': (
            subscriptions.filter(branch__marketing_leads__owner=request.user).distinct().filter(status=SchoolSubscription.Status.EXPIRED).count()
            if is_marketing else subscriptions.filter(status=SchoolSubscription.Status.EXPIRED).count()
        ),
        'pending_schools': (
            subscriptions.filter(branch__marketing_leads__owner=request.user).distinct().filter(status=SchoolSubscription.Status.PENDING).count()
            if is_marketing else subscriptions.filter(status=SchoolSubscription.Status.PENDING).count()
        ),
        'total_leads': leads.count(),
        'overdue_followups': leads.filter(
            next_follow_up_at__lt=now,
        ).exclude(status__in=[MarketingLead.Status.PAID, MarketingLead.Status.ACTIVE, MarketingLead.Status.LOST]).count(),
        'renewals_due': (
            subscriptions.filter(branch__marketing_leads__owner=request.user).distinct().filter(
            expires_at__lte=renewal_window,
            expires_at__gte=now,
            status=SchoolSubscription.Status.ACTIVE,
        ).count()
            if is_marketing else subscriptions.filter(
            expires_at__lte=renewal_window,
            expires_at__gte=now,
            status=SchoolSubscription.Status.ACTIVE,
        ).count()
        ),
        'paid_total': payments.filter(status=Payment.Status.PAID).aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0'),
        'payment_count': payments.filter(status=Payment.Status.PAID).count(),
        'pipeline': leads.values('status').annotate(count=Count('id')).order_by('status'),
        'recent_leads': leads.order_by('-updated_at')[:10],
        'recent_payments': payments.order_by('-created_at')[:10],
        'renewals': (
            subscriptions.filter(branch__marketing_leads__owner=request.user).distinct().filter(
            expires_at__lte=renewal_window,
            status=SchoolSubscription.Status.ACTIVE,
        ).select_related('branch').order_by('expires_at')[:10]
            if is_marketing else subscriptions.filter(
            expires_at__lte=renewal_window,
            status=SchoolSubscription.Status.ACTIVE,
        ).select_related('branch').order_by('expires_at')[:10]
        ),
    }
    return render(request, 'product/dashboard.html', context)


@super_admin_required
def product_settings(request):
    product_settings = ProductSettings.get_solo()
    if request.method == 'POST':
        form = ProductSettingsForm(request.POST, instance=product_settings)
        if form.is_valid():
            form.save()
            _audit(request.user, 'updated_product_settings', product_settings)
            messages.success(request, 'Product settings saved.')
            return redirect('product_settings')
    else:
        form = ProductSettingsForm(instance=product_settings)
    return render(
        request,
        'product/settings.html',
        {'active_nav': 'settings', 'form': form},
    )


@marketing_required
def marketing_leads(request):
    queryset = MarketingLead.objects.select_related('owner', 'branch')
    if request.user.role == User.Role.MARKETING:
        queryset = queryset.filter(Q(owner=request.user) | Q(owner__isnull=True))

    status = request.GET.get('status', '').strip()
    if status:
        queryset = queryset.filter(status=status)
    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(school_name__icontains=query)
            | Q(contact_person__icontains=query)
            | Q(contact_phone__icontains=query)
            | Q(contact_email__icontains=query)
        )
    owned_count = queryset.filter(owner=request.user).count()
    unassigned_count = queryset.filter(owner__isnull=True).count()
    overdue_count = queryset.filter(
        next_follow_up_at__lt=timezone.now(),
    ).exclude(status__in=[
        MarketingLead.Status.PAID,
        MarketingLead.Status.ACTIVE,
        MarketingLead.Status.LOST,
    ]).count()
    return render(
        request,
        'product/leads.html',
        {
            'active_nav': 'leads',
            'leads': queryset.order_by('-updated_at'),
            'status': status,
            'query': query,
            'statuses': MarketingLead.Status.choices,
            'owned_count': owned_count,
            'unassigned_count': unassigned_count,
            'overdue_count': overdue_count,
        },
    )


@marketing_required
def marketing_lead_create(request):
    if request.method == 'POST':
        form = MarketingLeadForm(request.POST)
        if form.is_valid():
            lead = form.save(commit=False)
            if request.user.role == User.Role.MARKETING and lead.owner_id is None:
                lead.owner = request.user
            lead.save()
            _audit(request.user, 'created_marketing_lead', lead)
            messages.success(request, 'School lead created.')
            return redirect('marketing_lead_detail', pk=lead.pk)
    else:
        form = MarketingLeadForm(initial={'owner': request.user})
    return render(request, 'product/lead_form.html', {'active_nav': 'leads', 'form': form})


@marketing_required
def marketing_lead_detail(request, pk):
    lead = get_object_or_404(MarketingLead.objects.select_related('owner', 'branch'), pk=pk)
    if (
        request.user.role == User.Role.MARKETING
        and lead.owner_id not in {None, request.user.pk}
    ):
        raise PermissionDenied

    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'claim':
            if lead.owner_id is None:
                lead.owner = request.user
                lead.save(update_fields=['owner', 'updated_at'])
                _audit(request.user, 'claimed_marketing_lead', lead)
                messages.success(request, 'Lead assigned to you.')
            return redirect('marketing_lead_detail', pk=lead.pk)
        if action == 'update_status':
            status = request.POST.get('status', '').strip()
            valid_statuses = {choice[0] for choice in MarketingLead.Status.choices}
            if status not in valid_statuses:
                messages.error(request, 'Choose a valid lead status.')
                return redirect('marketing_lead_detail', pk=lead.pk)
            lead.status = status
            lead.save(update_fields=['status', 'updated_at'])
            _audit(request.user, 'updated_marketing_lead_status', lead, {'status': status})
            messages.success(request, 'Lead status updated.')
            return redirect('marketing_lead_detail', pk=lead.pk)
        form = MarketingActivityForm(request.POST)
        if form.is_valid():
            activity = form.save(commit=False)
            activity.lead = lead
            activity.executive = request.user
            activity.save()
            lead.next_follow_up_at = activity.next_follow_up_at
            lead.save(update_fields=['next_follow_up_at', 'updated_at'])
            _audit(request.user, 'logged_marketing_activity', activity)
            messages.success(request, 'Marketing activity recorded.')
            return redirect('marketing_lead_detail', pk=lead.pk)
    else:
        form = MarketingActivityForm()

    return render(
        request,
        'product/lead_detail.html',
        {
            'active_nav': 'leads',
            'lead': lead,
            'activities': lead.activities.select_related('executive'),
            'payments': lead.payments.select_related('branch'),
            'form': form,
        },
    )


@super_admin_required
@require_POST
def payment_create(request, lead_id):
    lead = get_object_or_404(MarketingLead, pk=lead_id)
    if lead.status in {MarketingLead.Status.PAID, MarketingLead.Status.ACTIVE}:
        messages.error(request, 'This lead has already been paid.')
        return redirect('marketing_lead_detail', pk=lead.pk)

    product_settings = ProductSettings.get_solo()
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(request, 'Razorpay credentials are not configured.')
        return redirect('marketing_lead_detail', pk=lead.pk)

    base_amount, tax_amount, gross_amount = _tax_breakdown(
        product_settings,
        product_settings.setup_price,
    )
    gross_paise = product_settings.amount_to_paise(gross_amount)
    receipt = f'wr-{lead.pk}-{secrets.token_hex(4)}'

    response = requests.post(
        'https://api.razorpay.com/v1/orders',
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        json={
            'amount': gross_paise,
            'currency': product_settings.currency,
            'receipt': receipt,
            'notes': {'lead_id': str(lead.pk), 'kind': 'setup'},
        },
        timeout=20,
    )
    if not response.ok:
        messages.error(request, 'Razorpay could not create the payment order.')
        return redirect('marketing_lead_detail', pk=lead.pk)

    order = response.json()
    payment = Payment.objects.create(
        lead=lead,
        kind=Payment.Kind.SETUP,
        status=Payment.Status.CREATED,
        amount=base_amount,
        tax_amount=tax_amount,
        total_amount=gross_amount,
        currency=product_settings.currency,
        razorpay_order_id=order['id'],
    )
    lead.status = MarketingLead.Status.PAYMENT_PENDING
    lead.save(update_fields=['status', 'updated_at'])
    _audit(request.user, 'created_razorpay_order', payment, {
        'lead_id': lead.pk,
        'order_id': order['id'],
    })

    return render(
        request,
        'product/checkout.html',
        {
            'lead': lead,
            'payment': payment,
            'key_id': settings.RAZORPAY_KEY_ID,
            'amount_paise': gross_paise,
        },
    )


@super_admin_required
@require_POST
def renewal_create(request, branch_id):
    branch = get_object_or_404(Branch, pk=branch_id)
    lead = MarketingLead.objects.filter(branch=branch).first()
    if lead is None:
        messages.error(request, 'This school has no marketing lead/payment record.')
        return redirect('product_dashboard')

    product_settings = ProductSettings.get_solo()
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(request, 'Razorpay credentials are not configured.')
        return redirect('product_dashboard')

    base_amount, tax_amount, gross_amount = _tax_breakdown(
        product_settings,
        product_settings.renewal_price,
    )
    gross_paise = product_settings.amount_to_paise(gross_amount)
    receipt = f'wr-renew-{branch.pk}-{secrets.token_hex(4)}'
    response = requests.post(
        'https://api.razorpay.com/v1/orders',
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        json={
            'amount': gross_paise,
            'currency': product_settings.currency,
            'receipt': receipt,
            'notes': {'branch_id': str(branch.pk), 'kind': 'renewal'},
        },
        timeout=20,
    )
    if not response.ok:
        messages.error(request, 'Razorpay could not create the renewal order.')
        return redirect('product_dashboard')

    order = response.json()
    payment = Payment.objects.create(
        lead=lead,
        branch=branch,
        kind=Payment.Kind.RENEWAL,
        status=Payment.Status.CREATED,
        amount=base_amount,
        tax_amount=tax_amount,
        total_amount=gross_amount,
        currency=product_settings.currency,
        razorpay_order_id=order['id'],
    )
    _audit(request.user, 'created_renewal_order', payment, {
        'branch_id': branch.pk,
        'order_id': order['id'],
    })
    return render(
        request,
        'product/checkout.html',
        {
            'lead': lead,
            'payment': payment,
            'key_id': settings.RAZORPAY_KEY_ID,
            'amount_paise': gross_paise,
        },
    )


def _activate_paid_payment(payment, payment_id='', signature='', webhook_event_id=''):
    if payment.status == Payment.Status.PAID:
        return payment

    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.status == Payment.Status.PAID:
            return payment

        if payment.kind == Payment.Kind.RENEWAL:
            lead = payment.lead
            branch = payment.branch or lead.branch
            if branch is None:
                raise ValueError('Renewal payment must be linked to a school.')

            product_settings = ProductSettings.get_solo()
            subscription = SchoolSubscription.objects.select_for_update().get(branch=branch)
            base_expiry = subscription.expires_at
            if base_expiry is None or base_expiry < timezone.now():
                base_expiry = timezone.now()
            subscription.expires_at = _add_months(
                base_expiry,
                product_settings.renewal_period_months,
            )
            subscription.status = SchoolSubscription.Status.ACTIVE
            subscription.save(update_fields=['expires_at', 'status', 'updated_at'])

            lead.status = MarketingLead.Status.ACTIVE
            lead.save(update_fields=['status', 'updated_at'])
            payment.status = Payment.Status.PAID
            payment.razorpay_payment_id = payment_id
            payment.razorpay_signature = signature
            payment.webhook_event_id = webhook_event_id
            payment.paid_at = timezone.now()
            if not payment.invoice_number:
                payment.invoice_number = (
                    f'{product_settings.invoice_prefix}-{timezone.now().strftime("%Y")}-'
                    f'{payment.pk:06d}'
                )
            payment.save()
            return payment

        lead = payment.lead
        if lead.branch is None:
            branch = Branch.objects.create(
                name=lead.school_name,
                code=lead.code,
                address=lead.address,
                contact_person=lead.contact_person,
                contact_email=lead.contact_email,
                contact_phone=lead.contact_phone,
                is_active=True,
            )
            lead.branch = branch
        else:
            branch = lead.branch

        lead.status = MarketingLead.Status.PAID
        lead.save(update_fields=['status', 'branch', 'updated_at'])

        product_settings = ProductSettings.get_solo()
        activated_at = timezone.now()
        expires_at = _add_months(activated_at, product_settings.renewal_period_months)
        subscription, _ = SchoolSubscription.objects.get_or_create(
            branch=branch,
            defaults={
                'setup_price': payment.amount,
                'renewal_price': product_settings.renewal_price,
                'currency': payment.currency,
                'gst_percentage': product_settings.gst_percentage,
                'tax_mode': product_settings.tax_mode,
                'grace_days': product_settings.renewal_grace_days,
                'activated_at': activated_at,
                'expires_at': expires_at,
                'status': SchoolSubscription.Status.ACTIVE,
            },
        )
        if subscription.status != SchoolSubscription.Status.ACTIVE:
            subscription.status = SchoolSubscription.Status.ACTIVE
            subscription.activated_at = activated_at
            subscription.expires_at = expires_at
            subscription.save(update_fields=[
                'status',
                'activated_at',
                'expires_at',
                'updated_at',
            ])

        if not User.objects.filter(branch=branch, role=User.Role.BRANCH_ADMIN).exists():
            base_username = lead.code[:145] or f"school-{branch.pk}"
            username = base_username
            suffix = 1
            while User.objects.filter(username=username).exists():
                username = f'{base_username}-{suffix}'
                suffix += 1
            temporary_password = secrets.token_urlsafe(10)
            school_admin = User.objects.create(
                username=username,
                email=lead.contact_email,
                role=User.Role.BRANCH_ADMIN,
                branch=branch,
                is_active=True,
            )
            school_admin.set_password(temporary_password)
            school_admin.save(update_fields=['password'])

            if lead.contact_email:
                send_mail(
                    subject='Your WordRoots school account is ready',
                    message=(
                        f'Your WordRoots school account has been activated.\n\n'
                        f'Username: {username}\n'
                        f'Temporary password: {temporary_password}\n\n'
                        'Please change the password after signing in.'
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER,
                    recipient_list=[lead.contact_email],
                    fail_silently=True,
                )

        payment.status = Payment.Status.PAID
        payment.razorpay_payment_id = payment_id
        payment.razorpay_signature = signature
        payment.webhook_event_id = webhook_event_id
        payment.paid_at = activated_at
        if not payment.invoice_number:
            payment.invoice_number = (
                f'{product_settings.invoice_prefix}-{timezone.now().strftime("%Y")}-'
                f'{payment.pk:06d}'
            )
        payment.save()

        lead.status = MarketingLead.Status.ACTIVE
        lead.save(update_fields=['status', 'updated_at'])
    return payment


@require_POST
def payment_verify(request):
    order_id = request.POST.get('razorpay_order_id', '').strip()
    payment_id = request.POST.get('razorpay_payment_id', '').strip()
    signature = request.POST.get('razorpay_signature', '').strip()
    if not all([order_id, payment_id, signature]):
        return JsonResponse({'error': 'Missing payment details.'}, status=400)

    payment = get_object_or_404(Payment, razorpay_order_id=order_id)
    signed_data = f'{order_id}|{payment_id}'.encode()
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(),
        signed_data,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return JsonResponse({'error': 'Invalid payment signature.'}, status=400)

    _activate_paid_payment(payment, payment_id, signature)
    return JsonResponse({
        'saved': True,
        'invoice_number': payment.invoice_number,
    })


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET
    signature = request.headers.get('X-Razorpay-Signature', '')
    if not webhook_secret or not hmac.compare_digest(
        hmac.new(webhook_secret.encode(), request.body, hashlib.sha256).hexdigest(),
        signature,
    ):
        return JsonResponse({'error': 'Invalid webhook signature.'}, status=400)

    import json
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON.'}, status=400)

    event_id = payload.get('event_id') or payload.get('event') or ''
    payment_entity = (
        payload.get('payload', {})
        .get('payment', {})
        .get('entity', {})
    )
    order_id = payment_entity.get('order_id')
    payment_id = payment_entity.get('id', '')
    if payload.get('event') == 'payment.captured' and order_id:
        try:
            payment = Payment.objects.select_related('lead').get(
                razorpay_order_id=order_id,
            )
        except Payment.DoesNotExist:
            return JsonResponse({'error': 'Unknown order.'}, status=404)
        _activate_paid_payment(
            payment,
            payment_id,
            '',
            event_id,
        )
    return JsonResponse({'received': True})


@marketing_required
def payments_export(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="wordroots-payments.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'School',
        'Kind',
        'Status',
        'Amount',
        'Tax',
        'Total',
        'Currency',
        'Invoice',
        'Razorpay Order',
        'Razorpay Payment',
        'Paid At',
    ])
    payments = Payment.objects.select_related('lead', 'branch')
    if request.user.role == User.Role.MARKETING:
        payments = payments.filter(lead__owner=request.user)
    for payment in payments:
        writer.writerow([
            payment.branch.name if payment.branch else payment.lead.school_name,
            payment.kind,
            payment.status,
            payment.amount,
            payment.tax_amount,
            payment.total_amount,
            payment.currency,
            payment.invoice_number,
            payment.razorpay_order_id,
            payment.razorpay_payment_id,
            payment.paid_at,
        ])
    return response
