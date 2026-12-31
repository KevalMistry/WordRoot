from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.core.exceptions import ValidationError
from django.db.models import Q
from decimal import Decimal

class ClassificationType(models.TextChoices):
    GRADE = 'grade', 'Grade Wise'
    LEVEL = 'level', 'Level Wise'
    NONE = 'none', 'None/Direct'

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    classification_type = models.CharField(max_length=10, choices=ClassificationType.choices)
    def __str__(self):
        return self.name

class Blog(models.Model):
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='blogs/images/')
    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class VideoCourse(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to='videos/thumbnails/', blank=True, null=True)
    video_file = models.FileField(upload_to='videos/files/', blank=True, null=True, help_text='Upload an MP4 video file (optional if you provide a video URL).')
    video_url = models.URLField(blank=True, help_text='YouTube/Vimeo/external video URL (optional if you upload a file).')
    is_published = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-created_at']
        verbose_name = 'Video Course'
        verbose_name_plural = 'Video Courses'

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if not self.video_file and not self.video_url:
            raise ValidationError({'video_url': 'Provide a video file or a video URL.'})

    def get_embed_url(self):
        url = (self.video_url or '').strip()
        if not url:
            return ''
        import re
        # YouTube watch/share URLs -> embed
        m = re.search(r'(?:youtu\\.be/|youtube\\.com/(?:watch\\?v=|embed/|shorts/))([A-Za-z0-9_-]{6,})', url)
        if m:
            return f'https://www.youtube.com/embed/{m.group(1)}'
        # Vimeo
        m = re.search(r'vimeo\.com/(?:video/)?(\d+)', url)
        if m:
            return f'https://player.vimeo.com/video/{m.group(1)}'
        return url


class Testimonial(models.Model):
    name = models.CharField(max_length=255)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.content[:30]}"




class ContentGroup(models.Model):
    """
    Content groups that define access to content items.
    Assign content to groups, then assign users to content groups.
    """
    name = models.CharField(max_length=255, unique=True, help_text="Name of this content group")
    
    # Categories
    categories = models.ManyToManyField(Category, blank=True, related_name='content_groups')
    
    # Reading, Vocabulary, Grammar
    readings = models.ManyToManyField('reading.Reading', blank=True, related_name='content_groups')
    activities = models.ManyToManyField('vocabulary.GenericActivity', blank=True, related_name='content_groups')
    grammar_categories = models.ManyToManyField('grammar.GrammarCategory', blank=True, related_name='content_groups')
    
    # Beginner phonics items
    beginner_sound_activities = models.ManyToManyField('phonics.SoundActivity', blank=True, related_name='beginner_content_groups')
    beginner_blends = models.ManyToManyField('phonics.Blend', blank=True, related_name='beginner_content_groups')
    beginner_rhyming = models.ManyToManyField('phonics.Rhyming', blank=True, related_name='beginner_content_groups')
    beginner_tricky_words = models.ManyToManyField('phonics.TrickyWord', blank=True, related_name='beginner_content_groups')
    beginner_phases = models.ManyToManyField('phonics.Phase', blank=True, related_name='beginner_content_groups')
    beginner_blend_groups = models.ManyToManyField('phonics.BlendFor', blank=True, related_name='beginner_content_groups')
    beginner_rhyming_groups = models.ManyToManyField('phonics.RhymingFor', blank=True, related_name='beginner_content_groups')
    beginner_phase_groups = models.ManyToManyField('phonics.PhaseFor', blank=True, related_name='beginner_content_groups')
    
    # Intermediate phonics items
    intermediate_sound_activities = models.ManyToManyField('phonics.SoundActivity', blank=True, related_name='intermediate_content_groups')
    intermediate_blends = models.ManyToManyField('phonics.Blend', blank=True, related_name='intermediate_content_groups')
    intermediate_rhyming = models.ManyToManyField('phonics.Rhyming', blank=True, related_name='intermediate_content_groups')
    intermediate_tricky_words = models.ManyToManyField('phonics.TrickyWord', blank=True, related_name='intermediate_content_groups')
    intermediate_alternative_spellings = models.ManyToManyField('phonics.AlternativeSpelling', blank=True, related_name='intermediate_content_groups')
    intermediate_identify_words = models.ManyToManyField('phonics.IdentifyWords', blank=True, related_name='intermediate_content_groups')
    intermediate_blend_groups = models.ManyToManyField('phonics.BlendFor', blank=True, related_name='intermediate_content_groups')
    intermediate_rhyming_groups = models.ManyToManyField('phonics.RhymingFor', blank=True, related_name='intermediate_content_groups')
    intermediate_phase_groups = models.ManyToManyField('phonics.PhaseFor', blank=True, related_name='intermediate_content_groups')
    
    # Activity items
    spelling_groups = models.ManyToManyField('activity.SpellingGroup', blank=True, related_name='content_groups')
    long_vowel_sounds = models.ManyToManyField('activity.LongVowelSound', blank=True, related_name='content_groups')
    unscramble_activities = models.ManyToManyField('activity.UnscrambleActivity', blank=True, related_name='content_groups')
    expression_groups = models.ManyToManyField('activity.ExpressionGroup', blank=True, related_name='content_groups')
    
    class Meta:
        verbose_name = 'Content Group'
        verbose_name_plural = 'Content Groups'
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
    
    @staticmethod
    def get_content_for_user(user):
        """
        Get all content accessible to a user based on their ContentGroup.
        Returns a dictionary with all content types from the user's content group.
        """
        if not user.is_authenticated:
            return None
        
        if not user.content_group:
            return None
        
        content_group = user.content_group
        
        # Import models lazily to avoid circular imports
        from reading.models import Reading
        from vocabulary.models import GenericActivity
        from grammar.models import GrammarCategory
        from phonics.models import (
            SoundActivity, Blend, BlendFor, Rhyming, RhymingFor, TrickyWord, 
            AlternativeSpelling, Phase, PhaseFor, IdentifyWords
        )
        from activity.models import (
            SpellingGroup, LongVowelSound, UnscrambleActivity, ExpressionGroup
        )
        
        # Get content from the user's content group
        result = {
            'categories': content_group.categories.all(),
            'readings': content_group.readings.all(),
            'activities': content_group.activities.all(),
            'grammar_categories': content_group.grammar_categories.all(),
            'beginner_sound_activities': content_group.beginner_sound_activities.all(),
            'beginner_blends': content_group.beginner_blends.all(),
            'beginner_rhyming': content_group.beginner_rhyming.all(),
            'beginner_tricky_words': content_group.beginner_tricky_words.all(),
            'beginner_phases': content_group.beginner_phases.all(),
            'beginner_blend_groups': content_group.beginner_blend_groups.all(),
            'beginner_rhyming_groups': content_group.beginner_rhyming_groups.all(),
            'beginner_phase_groups': content_group.beginner_phase_groups.all(),
            'intermediate_sound_activities': content_group.intermediate_sound_activities.all(),
            'intermediate_blends': content_group.intermediate_blends.all(),
            'intermediate_rhyming': content_group.intermediate_rhyming.all(),
            'intermediate_tricky_words': content_group.intermediate_tricky_words.all(),
            'intermediate_alternative_spellings': content_group.intermediate_alternative_spellings.all(),
            'intermediate_identify_words': content_group.intermediate_identify_words.all(),
            'intermediate_blend_groups': content_group.intermediate_blend_groups.all(),
            'intermediate_rhyming_groups': content_group.intermediate_rhyming_groups.all(),
            'intermediate_phase_groups': content_group.intermediate_phase_groups.all(),
            'spelling_groups': content_group.spelling_groups.all(),
            'long_vowel_sounds': content_group.long_vowel_sounds.all(),
            'unscramble_activities': content_group.unscramble_activities.all(),
            'expression_groups': content_group.expression_groups.all(),
        }
        
        return result
    
    def __str__(self):
        return self.name

class Branch(models.Model):
    name = models.CharField(max_length=255, unique=True)
    code = models.SlugField(max_length=80, unique=True, help_text="Unique branch code/slug")
    address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=50, blank=True)
    logo = models.ImageField(upload_to='branches/logos/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Branch'
        verbose_name_plural = 'Branches'

    def __str__(self):
        return self.name


class ProductSettings(models.Model):
    currency = models.CharField(max_length=3, default='INR')
    setup_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    renewal_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_mode = models.CharField(
        max_length=20,
        choices=[
            ('blank', 'Not configured'),
            ('tax_exclusive', 'Tax exclusive'),
            ('tax_inclusive', 'Tax inclusive'),
            ('tax_exempt', 'Tax exempt'),
        ],
        default='blank',
    )
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    renewal_period_months = models.PositiveSmallIntegerField(default=12)
    renewal_grace_days = models.PositiveSmallIntegerField(default=0)
    razorpay_key_id = models.CharField(max_length=255, blank=True)
    invoice_prefix = models.CharField(max_length=20, default='WR')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Product setting'
        verbose_name_plural = 'Product settings'

    @classmethod
    def get_solo(cls):
        settings_obj, _ = cls.objects.get_or_create(pk=1)
        return settings_obj

    def tax_for_amount(self, amount):
        if self.tax_mode != 'tax_exclusive' or not self.gst_percentage:
            if self.tax_mode == 'tax_inclusive' and self.gst_percentage:
                tax_rate = self.gst_percentage / 100
                gross = amount
                base = gross / (1 + tax_rate)
                return gross - base
            return 0
        return amount * (self.gst_percentage / 100)

    def amount_to_paise(self, amount):
        return int((amount * 100).quantize(Decimal('1')))

    def __str__(self):
        return 'WordRoots product settings'


class MarketingLead(models.Model):
    class Status(models.TextChoices):
        APPROACHED = 'approached', 'Approached'
        CONTACTED = 'contacted', 'Contacted'
        DEMO_SCHEDULED = 'demo_scheduled', 'Demo scheduled'
        PROPOSAL_SENT = 'proposal_sent', 'Proposal sent'
        PAYMENT_PENDING = 'payment_pending', 'Payment pending'
        PAID = 'paid', 'Paid'
        ACTIVE = 'active', 'Active'
        LOST = 'lost', 'Lost'

    school_name = models.CharField(max_length=255)
    code = models.SlugField(max_length=80, unique=True)
    contact_person = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=50, blank=True)
    address = models.TextField(blank=True)
    lead_source = models.CharField(max_length=100, blank=True)
    owner = models.ForeignKey(
        'User',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='owned_marketing_leads',
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='marketing_leads',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPROACHED,
    )
    approached_at = models.DateTimeField(auto_now_add=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return self.school_name


class MarketingActivity(models.Model):
    class Channel(models.TextChoices):
        CALL = 'call', 'Call'
        EMAIL = 'email', 'Email'
        WHATSAPP = 'whatsapp', 'WhatsApp'
        VISIT = 'visit', 'Visit'
        DEMO = 'demo', 'Demo'

    lead = models.ForeignKey(
        MarketingLead,
        on_delete=models.CASCADE,
        related_name='activities',
    )
    executive = models.ForeignKey(
        'User',
        on_delete=models.PROTECT,
        related_name='marketing_activities',
    )
    channel = models.CharField(max_length=20, choices=Channel.choices)
    outcome = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    next_follow_up_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class SchoolSubscription(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Payment pending'
        ACTIVE = 'active', 'Active'
        EXPIRED = 'expired', 'Expired'
        SUSPENDED = 'suspended', 'Suspended'
        CANCELLED = 'cancelled', 'Cancelled'

    branch = models.OneToOneField(
        Branch,
        on_delete=models.PROTECT,
        related_name='subscription',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    setup_price = models.DecimalField(max_digits=12, decimal_places=2)
    renewal_price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    tax_mode = models.CharField(max_length=20, default='blank')
    activated_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    grace_days = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.branch.name} subscription'


class Payment(models.Model):
    class Kind(models.TextChoices):
        SETUP = 'setup', 'One-time setup'
        RENEWAL = 'renewal', 'Annual renewal'

    class Status(models.TextChoices):
        CREATED = 'created', 'Created'
        AUTHORIZED = 'authorized', 'Authorized'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'
        REFUNDED = 'refunded', 'Refunded'

    lead = models.ForeignKey(
        MarketingLead,
        on_delete=models.PROTECT,
        related_name='payments',
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='payments',
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    razorpay_order_id = models.CharField(max_length=255, unique=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    invoice_number = models.CharField(max_length=50, blank=True)
    webhook_event_id = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class AccountInvitation(models.Model):
    branch = models.OneToOneField(
        Branch,
        on_delete=models.CASCADE,
        related_name='account_invitation',
    )
    user = models.OneToOneField(
        'User',
        on_delete=models.CASCADE,
        related_name='account_invitation',
    )
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ProductAuditLog(models.Model):
    actor = models.ForeignKey(
        'User',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='product_audit_logs',
    )
    action = models.CharField(max_length=100)
    object_type = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class User(AbstractUser):
    """
    Custom User model with content_group field.
    Users can be assigned to a ContentGroup to control their content access.
    """
    class Role(models.TextChoices):
        SUPER_ADMIN = 'super_admin', 'Super Admin'
        BRANCH_ADMIN = 'branch_admin', 'Branch Admin'
        MARKETING = 'marketing', 'Marketing Executive'
        LEARNER = 'learner', 'Learner'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.LEARNER)
    branch = models.ForeignKey('Branch', on_delete=models.PROTECT, null=True, blank=True, related_name='users', help_text="Branch this user belongs to")
    content_group = models.ForeignKey('ContentGroup', on_delete=models.SET_NULL, null=True, blank=True, related_name='users', help_text="Content group that defines what content this user can access")
    website_tour_prompted = models.BooleanField(default=False)

    groups = models.ManyToManyField(
        'auth.Group',
        blank=True,
        related_name='core_user_set',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        blank=True,
        related_name='core_user_set',
        verbose_name='user permissions',
    )

    def clean(self):
        super().clean()
        errors = {}
        # Normalize legacy superusers as super admins when role is unset-like in forms.
        if self.is_superuser and self.role != self.Role.SUPER_ADMIN:
            # allow explicit superuser but enforce role consistency
            self.role = self.Role.SUPER_ADMIN

        if self.role == self.Role.SUPER_ADMIN:
            if not self.is_superuser:
                errors['is_superuser'] = 'Super admin must have superuser access.'
            if self.branch_id is not None:
                errors['branch'] = 'Super admin cannot belong to a branch.'
            qs = User.objects.filter(role=self.Role.SUPER_ADMIN)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                errors['role'] = 'Only one super admin account is allowed.'
        elif self.role == self.Role.BRANCH_ADMIN:
            if self.branch_id is None:
                errors['branch'] = 'Branch admin must belong to a branch.'
            if self.is_superuser:
                errors['is_superuser'] = 'Branch admin cannot be a superuser.'
        elif self.role == self.Role.MARKETING:
            if self.is_superuser:
                errors['is_superuser'] = 'Marketing executive cannot be a superuser.'
            if self.branch_id is not None:
                errors['branch'] = 'Marketing executive cannot belong to a branch.'
        elif self.role == self.Role.LEARNER:
            if self.is_superuser:
                errors['is_superuser'] = 'Learner cannot be a superuser.'
            # Existing users may be unassigned (decision #5); do not force branch for legacy rows.
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Keep role/flags consistent without breaking legacy saves.
        if self.is_superuser:
            self.role = self.Role.SUPER_ADMIN
            self.branch = None
            self.is_staff = True
        elif self.role == self.Role.SUPER_ADMIN:
            # Super admin role implies superuser/staff.
            self.is_superuser = True
            self.is_staff = True
            self.branch = None
        elif self.role == self.Role.BRANCH_ADMIN:
            self.is_superuser = False
            self.is_staff = False
        elif self.role == self.Role.MARKETING:
            self.is_superuser = False
            self.is_staff = False
            self.branch = None
        else:
            # Learner/default: preserve existing flags except superuser.
            if self.is_superuser:
                self.is_superuser = False
        super().save(*args, **kwargs)

    @property
    def is_super_admin_role(self):
        return self.role == self.Role.SUPER_ADMIN

    @property
    def is_branch_admin_role(self):
        return self.role == self.Role.BRANCH_ADMIN

    @property
    def is_learner_role(self):
        return self.role == self.Role.LEARNER

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['role'],
                condition=Q(role='super_admin'),
                name='unique_super_admin_role',
            )
        ]

class ScoreCard(models.Model):
    """Tracks user scores for activities (grammar, vocabulary, etc.)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scorecards')
    
    # Generic foreign key to support multiple activity types
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    activity = GenericForeignKey('content_type', 'object_id')
    
    total_questions = models.PositiveIntegerField(help_text="Total number of questions in the activity")
    correct_answers = models.PositiveIntegerField(help_text="Number of correct answers")
    score_percentage = models.DecimalField(max_digits=5, decimal_places=2, help_text="Score as percentage")
    completed_at = models.DateTimeField(auto_now_add=True, help_text="When the activity was completed")
    
    # Store answers as JSON for detailed tracking (optional)
    answers = models.JSONField(default=dict, blank=True, help_text="Detailed answers: {question_id: option_id}")
    
    class Meta:
        ordering = ['-completed_at']
        verbose_name = 'Score Card'
        verbose_name_plural = 'Score Cards'
        indexes = [
            models.Index(fields=['user', '-completed_at']),
            models.Index(fields=['content_type', 'object_id', '-completed_at']),
        ]
    
    def __str__(self):
        activity_name = getattr(self.activity, 'name', None) or getattr(self.activity, 'title', 'Unknown Activity')
        return f"{self.user.username} - {activity_name} ({self.score_percentage}%)"
    
    @property
    def is_passing(self):
        """Returns True if score is 70% or higher"""
        return self.score_percentage >= 70.0


class ActivityProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activity_progress')
    activity_path = models.CharField(max_length=500)
    first_completed_at = models.DateTimeField(auto_now_add=True)
    last_completed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_completed_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'activity_path'], name='unique_user_activity_progress'),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.activity_path}"