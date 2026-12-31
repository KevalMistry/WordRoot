from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import Group
from django.utils.html import format_html
from .models import (
    Category,
    Blog,
    Testimonial,
    ContentGroup,
    User,
    ScoreCard,
    Branch,
    VideoCourse,
    ProductSettings,
    MarketingLead,
    MarketingActivity,
    SchoolSubscription,
    Payment,
    AccountInvitation,
    ProductAuditLog,
)
from .context_processors import get_filtered_group_queryset

# Unregister Django Groups from admin - we use ContentGroups instead
admin.site.unregister(Group)
from ckeditor.widgets import CKEditorWidget
from django import forms
from django.http import JsonResponse
from django.urls import path
from django.template.loader import render_to_string
from reading.models import Reading
from vocabulary.models import GenericActivity
from grammar.models import GrammarCategory
from phonics.models import (
    SoundActivity, Blend, BlendFor, Rhyming, RhymingFor, TrickyWord, ReadAndListen, 
    AlternativeSpelling, Phase, PhaseFor, IdentifyWords
)
from activity.models import (
    SpellingGroup, LongVowelSound, UnscrambleActivity, ExpressionGroup
)
import json


@admin.register(ProductSettings)
class ProductSettingsAdmin(admin.ModelAdmin):
    list_display = ('currency', 'setup_price', 'renewal_price', 'tax_mode', 'gst_percentage', 'renewal_period_months')

    def has_add_permission(self, request):
        return not ProductSettings.objects.exists()


@admin.register(MarketingLead)
class MarketingLeadAdmin(admin.ModelAdmin):
    list_display = ('school_name', 'code', 'owner', 'status', 'next_follow_up_at', 'updated_at')
    list_filter = ('status', 'lead_source', 'owner')
    search_fields = ('school_name', 'code', 'contact_person', 'contact_email', 'contact_phone')
    readonly_fields = ('approached_at', 'updated_at')


@admin.register(MarketingActivity)
class MarketingActivityAdmin(admin.ModelAdmin):
    list_display = ('lead', 'executive', 'channel', 'outcome', 'created_at')
    list_filter = ('channel', 'executive')
    search_fields = ('lead__school_name', 'outcome', 'notes')


@admin.register(SchoolSubscription)
class SchoolSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('branch', 'status', 'setup_price', 'renewal_price', 'expires_at', 'grace_days')
    list_filter = ('status', 'currency')
    search_fields = ('branch__name', 'branch__code')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'lead', 'kind', 'status', 'total_amount', 'currency', 'paid_at')
    list_filter = ('status', 'kind', 'currency')
    search_fields = ('invoice_number', 'razorpay_order_id', 'razorpay_payment_id', 'lead__school_name')
    readonly_fields = (
        'amount',
        'tax_amount',
        'total_amount',
        'currency',
        'razorpay_order_id',
        'razorpay_payment_id',
        'razorpay_signature',
        'invoice_number',
        'webhook_event_id',
        'paid_at',
        'created_at',
    )


@admin.register(AccountInvitation)
class AccountInvitationAdmin(admin.ModelAdmin):
    list_display = ('branch', 'user', 'expires_at', 'used_at', 'created_at')
    readonly_fields = ('token', 'expires_at', 'used_at', 'created_at')


@admin.register(ProductAuditLog)
class ProductAuditLogAdmin(admin.ModelAdmin):
    list_display = ('actor', 'action', 'object_type', 'object_id', 'created_at')
    list_filter = ('action', 'object_type')
    readonly_fields = ('actor', 'action', 'object_type', 'object_id', 'details', 'created_at')



@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'classification_type',)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ('name',)

class BlogAdminForm(forms.ModelForm):
    content = forms.CharField(widget=CKEditorWidget())

    class Meta:
        model = Blog
        fields = '__all__'

@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):
    form = BlogAdminForm
    list_display = ('title', 'created_at', 'updated_at')
    search_fields = ('title',)
    readonly_fields = ('created_at', 'updated_at')

@admin.register(VideoCourse)
class VideoCourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_published', 'display_order', 'created_at')
    list_filter = ('is_published', 'created_at')
    search_fields = ('title', 'description', 'video_url')
    list_editable = ('is_published', 'display_order')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Video details', {'fields': ('title', 'description', 'thumbnail', 'is_published', 'display_order')}),
        ('Video source', {'fields': ('video_file', 'video_url'), 'description': 'Upload a video file or provide an external video URL (YouTube/Vimeo supported).'}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )



admin.site.register(Testimonial)

class AdminUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = '__all__'

    def clean(self):
        cleaned = super().clean()
        # Let model.clean() be the source of truth, but surface nicely in admin.
        role = cleaned.get('role')
        branch = cleaned.get('branch')
        is_superuser = cleaned.get('is_superuser')
        if role == User.Role.SUPER_ADMIN and branch:
            self.add_error('branch', 'Super admin cannot belong to a branch.')
        if role in {User.Role.BRANCH_ADMIN, User.Role.LEARNER} and is_superuser:
            self.add_error('is_superuser', 'Only the super admin can have superuser access.')
        if role == User.Role.BRANCH_ADMIN and not branch:
            self.add_error('branch', 'Branch admin must belong to a branch.')
        if role == User.Role.SUPER_ADMIN:
            qs = User.objects.filter(role=User.Role.SUPER_ADMIN)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('role', 'Only one super admin account is allowed.')
        return cleaned


class AdminUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'role', 'branch')

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        branch = cleaned.get('branch')
        if role == User.Role.SUPER_ADMIN and branch:
            self.add_error('branch', 'Super admin cannot belong to a branch.')
        if role == User.Role.BRANCH_ADMIN and not branch:
            self.add_error('branch', 'Branch admin must belong to a branch.')
        if role == User.Role.SUPER_ADMIN and User.objects.filter(role=User.Role.SUPER_ADMIN).exists():
            self.add_error('role', 'Only one super admin account is allowed.')
        return cleaned


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'contact_person', 'contact_phone', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code', 'contact_person', 'contact_email', 'contact_phone', 'address')
    prepopulated_fields = {"code": ("name",)}
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Branch', {'fields': ('name', 'code', 'logo', 'is_active')}),
        ('Contact & address', {'fields': ('contact_person', 'contact_email', 'contact_phone', 'address')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


# Register custom User admin with content_group field
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin with role/branch/content_group fields - Groups/Permissions removed."""
    form = AdminUserChangeForm
    add_form = AdminUserCreationForm
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Role & branch', {
            'fields': ('role', 'branch'),
            'description': 'Super Admin is global (single account). Branch Admin and Learner must belong to a branch. Existing users may remain unassigned until mapped by super admin.'
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser'),
            'description': 'Super admin access is controlled by role/superuser. Branch admins and learners should not be superusers.'
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
        ('Content Access', {
            'fields': ('content_group',),
            'description': 'Assign a content group to control what content this user can access.'
        }),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2', 'role', 'branch', 'content_group', 'is_active', 'is_staff'),
        }),
    )
    list_display = ('username', 'email', 'role', 'branch', 'content_group', 'is_staff', 'is_active')
    list_filter = ('role', 'branch', 'is_staff', 'is_superuser', 'is_active', 'content_group')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'branch__name', 'branch__code')
    ordering = ('username',)
    filter_horizontal = ()
    list_select_related = ('branch', 'content_group')



@admin.register(ContentGroup)
class ContentGroupAdmin(admin.ModelAdmin):
    """
    Admin interface for managing content groups.
    Assign content to groups here, then assign users to content groups in User admin.
    """
    list_display = ('name', 'get_content_summary')
    search_fields = ('name',)
    filter_horizontal = (
        'categories', 'readings', 'activities', 'grammar_categories',
        'beginner_sound_activities', 'beginner_blends', 'beginner_rhyming', 
        'beginner_tricky_words', 'beginner_phases',
        'beginner_blend_groups', 'beginner_rhyming_groups', 'beginner_phase_groups',
        'intermediate_sound_activities', 'intermediate_blends', 'intermediate_rhyming',
        'intermediate_tricky_words', 'intermediate_alternative_spellings', 'intermediate_identify_words',
        'intermediate_blend_groups', 'intermediate_rhyming_groups', 'intermediate_phase_groups',
        'spelling_groups', 'long_vowel_sounds', 'unscramble_activities', 'expression_groups'
    )
    
    def formfield_for_manytomany(self, db_field, request, **kwargs):
        """Filter fields based on categories and selected items."""
        obj = kwargs.get('obj')
        
        if db_field.name == 'categories':
            kwargs['queryset'] = Category.objects.exclude(
                slug__icontains='grade'
            ).exclude(
                name__icontains='grade'
            ).exclude(
                name__icontains='activity'
            )
        
        # Filter group fields based on selected individual items using helper function
        elif db_field.name in [
            'beginner_blend_groups', 'beginner_rhyming_groups', 'beginner_phase_groups',
            'intermediate_blend_groups', 'intermediate_rhyming_groups', 'intermediate_phase_groups'
        ]:
            filtered_queryset = get_filtered_group_queryset(obj, db_field.name)
            if filtered_queryset is not None:
                kwargs['queryset'] = filtered_queryset
        
        return super().formfield_for_manytomany(db_field, request, **kwargs)
    
    fieldsets = (
        ('Content Group Name', {
            'fields': ('name',),
            'description': 'Enter a name for this content group. Users assigned to this group will have access to all selected content below.'
        }),
        ('Core App', {
            'fields': ('categories',),
            'description': 'Core categories that organize content across all apps. (Grade categories are excluded)'
        }),
        ('Reading App', {
            'fields': ('readings',),
            'description': 'Reading content items.'
        }),
        ('Vocabulary App', {
            'fields': ('activities',),
            'description': 'Vocabulary activity items.'
        }),
        ('Grammar App', {
            'fields': ('grammar_categories',),
            'description': 'Grammar category items.'
        }),
        ('Phonics App - Beginner Level', {
            'fields': (
                'beginner_sound_activities', 'beginner_blends', 'beginner_rhyming', 
                'beginner_tricky_words', 'beginner_phases', 'beginner_phase_groups',
            ),
            'description': 'Beginner level phonics items. Groups include all items in those groups.'
        }),
        ('Phonics App - Intermediate Level', {
            'fields': (
                'intermediate_sound_activities', 'intermediate_blends', 'intermediate_rhyming',
                'intermediate_tricky_words', 'intermediate_alternative_spellings', 'intermediate_identify_words',
                'intermediate_blend_groups', 'intermediate_rhyming_groups', 'intermediate_phase_groups'
            ),
            'description': 'Intermediate level phonics items. Groups include all items in those groups.'
        }),
        ('Activity App', {
            'fields': ('spelling_groups', 'long_vowel_sounds', 'unscramble_activities', 'expression_groups'),
            'description': 'Activity items including spelling, vowel sounds, unscramble, and expression groups.'
        }),
    )
    
    def get_content_summary(self, obj):
        """Display summary of content assigned to this group"""
        if not obj.pk:
            return '-'
        counts = []
        if obj.categories.exists():
            counts.append(f"{obj.categories.count()} categories")
        if obj.readings.exists():
            counts.append(f"{obj.readings.count()} readings")
        if obj.activities.exists():
            counts.append(f"{obj.activities.count()} activities")
        if obj.grammar_categories.exists():
            counts.append(f"{obj.grammar_categories.count()} grammar")
        beginner_count = (obj.beginner_sound_activities.count() + obj.beginner_blends.count() + 
                         obj.beginner_rhyming.count() + obj.beginner_tricky_words.count() + 
                         obj.beginner_phases.count())
        if beginner_count > 0:
            counts.append(f"{beginner_count} beginner items")
        intermediate_count = (obj.intermediate_sound_activities.count() + obj.intermediate_blends.count() + 
                             obj.intermediate_rhyming.count() + obj.intermediate_tricky_words.count() + 
                             obj.intermediate_alternative_spellings.count() + obj.intermediate_identify_words.count())
        if intermediate_count > 0:
            counts.append(f"{intermediate_count} intermediate items")
        return ', '.join(counts) if counts else 'No content'
    get_content_summary.short_description = 'Content Summary'
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        # Filter querysets based on categories
        beginner_category = Category.objects.filter(slug='beginner').first()
        intermediate_category = Category.objects.filter(slug='intermediate').first()
        
        if beginner_category:
            form.base_fields['beginner_sound_activities'].queryset = SoundActivity.objects.filter(category=beginner_category)
            form.base_fields['beginner_blends'].queryset = Blend.objects.filter(category=beginner_category)
            form.base_fields['beginner_rhyming'].queryset = Rhyming.objects.filter(category=beginner_category)
            form.base_fields['beginner_tricky_words'].queryset = TrickyWord.objects.filter(category=beginner_category)
            form.base_fields['beginner_phases'].queryset = Phase.objects.filter(category=beginner_category)
        
        if intermediate_category:
            form.base_fields['intermediate_sound_activities'].queryset = SoundActivity.objects.filter(category=intermediate_category)
            form.base_fields['intermediate_blends'].queryset = Blend.objects.filter(category=intermediate_category)
            form.base_fields['intermediate_rhyming'].queryset = Rhyming.objects.filter(category=intermediate_category)
            form.base_fields['intermediate_tricky_words'].queryset = TrickyWord.objects.filter(category=intermediate_category)
            form.base_fields['intermediate_alternative_spellings'].queryset = AlternativeSpelling.objects.filter(category=intermediate_category)
            form.base_fields['intermediate_identify_words'].queryset = IdentifyWords.objects.filter(category=intermediate_category)
        
        return form


@admin.register(ScoreCard)
class ScoreCardAdmin(admin.ModelAdmin):
    """Admin interface for viewing user scorecards."""
    list_display = ('user', 'activity_display', 'score_display', 'total_questions', 'correct_answers', 'completed_at','is_passing_display')
    list_filter = ('completed_at', 'content_type', 'user', 'score_percentage')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('completed_at', 'score_percentage', 'answers_display', 'activity_display')
    date_hierarchy = 'completed_at'
    ordering = ('-completed_at',)
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'content_type', 'object_id', 'activity_display')
        }),
        ('Score Details', {
            'fields': ('total_questions', 'correct_answers', 'score_percentage', 'completed_at')
        }),
        ('Detailed Answers', {
            'fields': ('answers_display',),
            'classes': ('collapse',)
        }),
    )
    
    def activity_display(self, obj):
        """Display the activity name."""
        if obj.activity:
            activity_name = getattr(obj.activity, 'name', None) or getattr(obj.activity, 'title', None) or str(obj.activity)
            return f"{obj.content_type.model}: {activity_name}"
        return f"{obj.content_type.model} (ID: {obj.object_id})"
    activity_display.short_description = 'Activity'
    
    def score_display(self, obj):
        """Display score with color coding."""
        percentage = float(obj.score_percentage)
        color = '#28a745' if percentage >= 70 else '#ffc107' if percentage >= 50 else '#dc3545'
        percentage_str = f'{percentage:.1f}%'
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, percentage_str)
    score_display.short_description = 'Score'
    
    def is_passing_display(self, obj):
        """Display pass/fail/excellent status based on score."""
        percentage = float(obj.score_percentage)
        if percentage >= 80:
            return format_html('<span style="color: #28a745; font-weight: bold;">⭐ Excellent</span>')
        elif percentage >= 35:
            return format_html('<span style="color: #28a745; font-weight: bold;">✓ Pass</span>')
        else:
            return format_html('<span style="color: #dc3545; font-weight: bold;">✗ Fail</span>')
    is_passing_display.short_description = 'Status'
    
    def answers_display(self, obj):
        """Display detailed answers in a readable format."""
        if not obj.answers:
            return 'No detailed answers available.'
        
        from django.utils.html import escape
        from django.utils.safestring import mark_safe
        from grammar.models import GrammarQuestion, GrammarOption
        
        rows_html = []
        rows_html.append('<tr style="background-color: #f8f9fa;"><th style="padding: 8px; border: 1px solid #dee2e6;">Question</th><th style="padding: 8px; border: 1px solid #dee2e6;">Answer</th><th style="padding: 8px; border: 1px solid #dee2e6;">Status</th></tr>')
        
        for question_id, answer_data in obj.answers.items():
            try:
                question = GrammarQuestion.objects.get(id=question_id)
                option = GrammarOption.objects.get(id=answer_data['option_id'])
                is_correct = answer_data['is_correct']
                
                status_color = '#28a745' if is_correct else '#dc3545'
                status_text = '✓ Correct' if is_correct else '✗ Incorrect'
                
                # Build row HTML as string with proper escaping
                row_html = (
                    '<tr>'
                    '<td style="padding: 8px; border: 1px solid #dee2e6;">{}</td>'
                    '<td style="padding: 8px; border: 1px solid #dee2e6;">{}</td>'
                    '<td style="padding: 8px; border: 1px solid #dee2e6; color: {}; font-weight: bold;">{}</td>'
                    '</tr>'
                ).format(
                    escape(question.question[:50]) + '...',
                    escape(option.option_text),
                    status_color,
                    status_text
                )
                rows_html.append(row_html)
            except (GrammarQuestion.DoesNotExist, GrammarOption.DoesNotExist):
                continue
        
        # Build complete table HTML
        table_html = '<table style="width: 100%; border-collapse: collapse;">' + ''.join(rows_html) + '</table>'
        return mark_safe(table_html)
    answers_display.short_description = 'Detailed Answers'
    
    def get_queryset(self, request):
        """Optimize queryset with select_related (GenericForeignKey can't use select_related)."""
        qs = super().get_queryset(request)
        return qs.select_related('user', 'content_type')





