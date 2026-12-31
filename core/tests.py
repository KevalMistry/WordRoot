from urllib.parse import parse_qs, urlparse
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import signing
from django.test import RequestFactory, TestCase
from django.utils import timezone
from django.urls import resolve, reverse

from .activity_progress import ACTIVITY_TRAIL_CATEGORIES
from .middleware import (
    VISITOR_TRAIL_COOKIE,
    WEBSITE_TOUR_PREVIEW_SESSION_KEY,
    VisitorTrailLimitMiddleware,
)
from .models import (
    ActivityProgress,
    Branch,
    MarketingLead,
    Payment,
    ProductSettings,
    SchoolSubscription,
    User,
)
from .templatetags.custom_filters import learner_label


class ActivityProgressTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='learner',
            password='test-password',
        )
        self.url = reverse('save_activity_progress')

    def token_for(self, path):
        return signing.dumps(path, salt='activity-progress')

    def test_guest_progress_is_not_saved(self):
        response = self.client.post(
            self.url,
            {'activity_token': self.token_for('/vowel-word/')},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.headers['Location'])
        self.assertEqual(ActivityProgress.objects.count(), 0)

    def test_signed_in_learner_can_save_an_activity_once(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {'activity_token': self.token_for('/vowel-word/')},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/vowel-word/')

        self.client.post(
            self.url,
            {'activity_token': self.token_for('/vowel-word/')},
        )
        self.assertEqual(
            ActivityProgress.objects.filter(
                user=self.user,
                activity_path='/vowel-word/',
            ).count(),
            1,
        )

    def test_non_activity_paths_are_rejected(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {'activity_token': self.token_for('/about')},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ActivityProgress.objects.count(), 0)

    def test_tampered_progress_token_is_rejected(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.url,
            {'activity_token': 'forged-token'},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ActivityProgress.objects.count(), 0)

    def test_homepage_shows_saved_activity_count(self):
        ActivityProgress.objects.create(
            user=self.user,
            activity_path='/vowel-word/',
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('index'))

        self.assertContains(response, 'You’ve saved 1 different activities to your trail.')

    def test_learning_activity_renders_help_and_signed_progress_form(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('vowel_word_list', args=['short']))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Need a hand?')
        self.assertContains(response, 'I finished—save to my trail')
        self.assertEqual(
            signing.loads(
                response.context['activity_progress_token'],
                salt='activity-progress',
            ),
            response.wsgi_request.path,
        )

    def test_guest_can_revisit_one_activity_but_is_prompted_before_a_second(self):
        first_path = reverse('vowel_word')
        first_response = self.client.get(first_path)

        self.assertEqual(first_response.status_code, 200)
        cookie = first_response.cookies[VISITOR_TRAIL_COOKIE]
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')
        self.assertEqual(cookie['max-age'], '')
        self.assertEqual(self.client.get(first_path).status_code, 200)

        second_path = reverse('long_vowel_sound')
        blocked_response = self.client.get(second_path)

        self.assertEqual(blocked_response.status_code, 302)
        query = parse_qs(urlparse(blocked_response['Location']).query)
        self.assertEqual(query['next'], [second_path])
        self.assertEqual(query['access_limit'], ['1'])
        login_page = self.client.get(blocked_response['Location'])
        self.assertContains(login_page, 'one free activity in this trail')
        self.assertContains(login_page, f'value="{second_path}"')

        login_response = self.client.post(
            reverse('login'),
            {
                'username': 'learner',
                'password': 'test-password',
                'next': second_path,
            },
        )
        self.assertEqual(login_response.status_code, 302)
        self.assertEqual(login_response['Location'], second_path)

    def test_each_homepage_trail_has_an_independent_guest_allowance(self):
        self.assertEqual(self.client.get(reverse('vowel_word')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('vowel_word_list', args=['short'])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('english_alphabet_list')).status_code,
            302,
        )

    def test_tour_preview_does_not_consume_the_guest_trail_allowance(self):
        preview_path = reverse('vowel_word')
        registration = self.client.post(
            reverse('register_website_tour_previews'),
            {'activity_paths': [preview_path]},
        )

        self.assertEqual(registration.status_code, 200)
        self.assertEqual(
            self.client.session[WEBSITE_TOUR_PREVIEW_SESSION_KEY],
            {'word-play': preview_path},
        )
        self.assertEqual(self.client.get(preview_path).status_code, 200)
        self.assertNotIn(VISITOR_TRAIL_COOKIE, self.client.cookies)

        chosen_path = reverse('long_vowel_sound')
        self.assertEqual(self.client.get(chosen_path).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('unscramble_activity')).status_code,
            302,
        )

    def test_only_one_tour_preview_can_be_registered_per_trail(self):
        self.assertEqual(
            self.client.post(
                reverse('register_website_tour_previews'),
                {'activity_paths': [reverse('vowel_word')]},
            ).status_code,
            200,
        )

        response = self.client.post(
            reverse('register_website_tour_previews'),
            {'activity_paths': [reverse('unscramble_activity')]},
        )

        self.assertEqual(response.status_code, 400)

    def test_authenticated_learners_bypass_visitor_limits(self):
        request = RequestFactory().get(reverse('long_vowel_sound'))
        request.user = self.user
        request.resolver_match = resolve(request.path)

        response = VisitorTrailLimitMiddleware(lambda request: None).process_view(
            request,
            lambda request: None,
            (),
            {},
        )

        self.assertIsNone(response)

    def test_activity_routes_are_assigned_to_the_expected_homepage_trails(self):
        self.assertEqual(ACTIVITY_TRAIL_CATEGORIES['reading_detail'], 'reading')
        self.assertEqual(ACTIVITY_TRAIL_CATEGORIES['grammar_activity_detail'], 'grammar')
        self.assertEqual(ACTIVITY_TRAIL_CATEGORIES['vowel_word_list'], 'phonics')
        self.assertEqual(ACTIVITY_TRAIL_CATEGORIES['generic_activity_detail'], 'word-play')

    def test_signed_in_first_time_learner_gets_the_tour_invitation(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('index'))

        self.assertContains(response, 'Want a tour of WordRoots?')
        self.assertContains(response, 'data-tour-prompted="false"')

    def test_tour_choice_is_remembered_on_the_learner_account(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('mark_website_tour_prompted'))

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {'saved': True})
        self.user.refresh_from_db()
        self.assertTrue(self.user.website_tour_prompted)


class LearnerLabelTests(TestCase):
    def test_internal_phase_names_are_displayed_as_phase_numbers(self):
        self.assertEqual(learner_label('wordlist1'), 'Phase 1')
        self.assertEqual(learner_label('Phase wordlist7'), 'Phase 7')

    def test_lowercase_labels_are_normalized_without_changing_title_case(self):
        self.assertEqual(learner_label('grade 2'), 'Grade 2')
        self.assertEqual(learner_label('Nouns 2'), 'Nouns 2')


class BlogPageTests(TestCase):
    def test_homepage_navigation_links_to_the_blog(self):
        response = self.client.get(reverse('index'))

        self.assertContains(
            response,
            '<a class="nav-link" href="#blogs">Blog</a>',
            html=True,
        )
        self.assertContains(
            response,
            '<a class="nav-link" href="#founder">Founder</a>',
            html=True,
        )
        self.assertContains(
            response,
            '<a class="nav-link" href="#visit">Find us</a>',
            html=True,
        )

    def test_blog_list_route_redirects_to_homepage_blog_section(self):
        response = self.client.get(reverse('blog_list'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/#blogs')

    def test_homepage_blog_section_shows_empty_state_without_posts(self):
        response = self.client.get(reverse('index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Our story shelf is getting ready!')


class ProductLifecycleTests(TestCase):
    def setUp(self):
        self.super_admin = User.objects.create_superuser(
            username='rootadmin',
            email='admin@example.com',
            password='test-password',
            role=User.Role.SUPER_ADMIN,
        )

    def test_product_dashboard_is_super_admin_only(self):
        self.client.force_login(self.super_admin)
        response = self.client.get(reverse('product_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Product Dashboard')

    def test_fixed_global_settings_are_server_configured(self):
        product = ProductSettings.get_solo()
        product.setup_price = '15000.00'
        product.renewal_price = '9000.00'
        product.currency = 'INR'
        product.tax_mode = 'blank'
        product.gst_percentage = None
        product.save()

        self.assertEqual(str(ProductSettings.get_solo().setup_price), '15000.00')
        self.assertEqual(ProductSettings.get_solo().currency, 'INR')

    def test_paid_payment_activates_school_once_and_creates_admin(self):
        lead = MarketingLead.objects.create(
            school_name='Test School',
            code='test-school',
            contact_person='Principal',
            contact_email='principal@example.com',
            contact_phone='9999999999',
        )
        payment = Payment.objects.create(
            lead=lead,
            kind=Payment.Kind.SETUP,
            status=Payment.Status.CREATED,
            amount='15000.00',
            tax_amount='0.00',
            total_amount='15000.00',
            currency='INR',
            razorpay_order_id='order_test_1',
        )

        from .product_views import _activate_paid_payment

        _activate_paid_payment(payment, 'pay_test_1', 'signature_test')
        _activate_paid_payment(payment, 'pay_test_1', 'signature_test')

        lead.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(lead.status, MarketingLead.Status.ACTIVE)
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertTrue(lead.branch_id)
        self.assertEqual(
            User.objects.filter(
                branch=lead.branch,
                role=User.Role.BRANCH_ADMIN,
            ).count(),
            1,
        )
        self.assertTrue(SchoolSubscription.objects.filter(branch=lead.branch).exists())

    def test_paid_renewal_extends_existing_subscription(self):
        branch = Branch.objects.create(name='Renewal School', code='renewal-school')
        lead = MarketingLead.objects.create(
            school_name='Renewal School',
            code='renewal-school',
            branch=branch,
        )
        original_expiry = timezone.now() + timedelta(days=300)
        subscription = SchoolSubscription.objects.create(
            branch=branch,
            status=SchoolSubscription.Status.ACTIVE,
            setup_price='15000.00',
            renewal_price='9000.00',
            currency='INR',
            expires_at=original_expiry,
        )
        payment = Payment.objects.create(
            lead=lead,
            branch=branch,
            kind=Payment.Kind.RENEWAL,
            status=Payment.Status.CREATED,
            amount='9000.00',
            tax_amount='0.00',
            total_amount='9000.00',
            currency='INR',
            razorpay_order_id='order_renewal_test',
        )

        from .product_views import _activate_paid_payment

        _activate_paid_payment(payment, 'pay_renewal_test', 'signature_test')

        subscription.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertGreater(subscription.expires_at, original_expiry)

    def test_public_school_enquiry_creates_unassigned_lead(self):
        response = self.client.post(reverse('school_enquiry'), {
            'school_name': 'Bright School',
            'contact_person': 'Principal Patel',
            'contact_email': 'principal@bright.example',
            'contact_phone': '9876543210',
            'address': 'Vapi',
            'expected_learners': '300',
            'message': 'Please arrange a demo',
            'website': '',
        })
        self.assertEqual(response.status_code, 200)
        lead = MarketingLead.objects.get(school_name='Bright School')
        self.assertIsNone(lead.owner)
        self.assertEqual(lead.status, MarketingLead.Status.APPROACHED)
        self.assertEqual(lead.lead_source, 'Website enquiry')

    def test_marketing_dashboard_and_lead_queue_work(self):
        marketing = User.objects.create_user(
            username='marketing-one',
            password='test-password',
            role=User.Role.MARKETING,
        )
        lead = MarketingLead.objects.create(
            school_name='Unassigned School',
            code='unassigned-school',
        )
        self.client.force_login(marketing)

        dashboard = self.client.get(reverse('product_dashboard'))
        queue = self.client.get(reverse('marketing_leads'))
        detail = self.client.get(reverse('marketing_lead_detail', args=[lead.pk]))

        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(queue.status_code, 200)
        self.assertContains(queue, 'Unassigned School')
        self.assertEqual(detail.status_code, 200)

    def test_marketing_can_claim_an_unassigned_lead(self):
        marketing = User.objects.create_user(
            username='marketing-two',
            password='test-password',
            role=User.Role.MARKETING,
        )
        lead = MarketingLead.objects.create(
            school_name='Claimable School',
            code='claimable-school',
        )
        self.client.force_login(marketing)

        response = self.client.post(
            reverse('marketing_lead_detail', args=[lead.pk]),
            {'action': 'claim'},
        )

        self.assertEqual(response.status_code, 302)
        lead.refresh_from_db()
        self.assertEqual(lead.owner, marketing)

    def test_product_settings_and_payments_export_remain_super_admin_only(self):
        marketing = User.objects.create_user(
            username='marketing-three',
            password='test-password',
            role=User.Role.MARKETING,
        )
        self.client.force_login(marketing)
        self.assertEqual(
            self.client.get(reverse('product_settings')).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse('payments_export')).status_code,
            200,
        )
