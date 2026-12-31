"""
URL configuration for wordroot_literacy project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path

# Restrict Django admin to super admins only.
_admin_has_permission = admin.site.has_permission
def _super_admin_only_has_permission(request):
    user = getattr(request, 'user', None)
    return bool(
        user
        and user.is_active
        and (user.is_superuser or getattr(user, 'role', None) == 'super_admin')
        and _admin_has_permission(request)
    )
admin.site.has_permission = _super_admin_only_has_permission

from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from core.views import index_view,about_view,blog_list,blog_detail,contact_us_view,save_activity_progress,mark_website_tour_prompted,register_website_tour_previews,video_course_list
from core.views_auth import RoleBasedLoginView
from core.branch_views import (
    branch_dashboard, branch_learner_list, branch_learner_create,
    branch_learner_detail, branch_learner_edit,
)
from reading.views import reading_detail
from activity.views import spelling_drag_drop, long_vowel_sound, unscramble_activity, expression_group_detail, vowel_word
from phonics.views import vowel_word_list, sound_activity_list, blend_list, blend_for_list,english_alphabet_list
from phonics.views import rhyming_list,tricky_word_list,phase_view,read_listen_list,alternative_spelling_list,alternative_spelling_detail,identify_words_list
from vocabulary.views import generic_activity_detail,submit_vocabulary_score 
from grammar.views import gramamr_activity_list,grammar_activity_detail,dragdrop_activity_detail,pick_words_activity_detail,submit_score
from django.contrib.auth import views as auth_views
from core.product_views import (
    product_dashboard,
    product_settings,
    marketing_leads,
    marketing_lead_create,
    marketing_lead_detail,
    payment_create,
    renewal_create,
    payment_verify,
    razorpay_webhook,
    payments_export,
    school_enquiry,
)
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', index_view, name='index'),
    path('about', about_view, name='about'),
    path('blogs/', blog_list, name='blog_list'),
    path('blogs/<int:pk>/', blog_detail, name='blog_detail'),
    path('video-courses/', video_course_list, name='video_course_list'),
    path('login/', RoleBasedLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('contact/', contact_us_view, name='contact_us'),
    path('school-enquiry/', school_enquiry, name='school_enquiry'),
    path('activity-progress/save/', save_activity_progress, name='save_activity_progress'),
    path('website-tour/choice/', mark_website_tour_prompted, name='mark_website_tour_prompted'),
    path('website-tour/previews/', register_website_tour_previews, name='register_website_tour_previews'),

    path('branch/', branch_dashboard, name='branch_dashboard'),
    path('branch/learners/', branch_learner_list, name='branch_learner_list'),
    path('branch/learners/add/', branch_learner_create, name='branch_learner_create'),
    path('branch/learners/<int:pk>/', branch_learner_detail, name='branch_learner_detail'),
    path('branch/learners/<int:pk>/edit/', branch_learner_edit, name='branch_learner_edit'),

    path('product/', product_dashboard, name='product_dashboard'),
    path('product/settings/', product_settings, name='product_settings'),
    path('product/leads/', marketing_leads, name='marketing_leads'),
    path('product/leads/add/', marketing_lead_create, name='marketing_lead_create'),
    path('product/leads/<int:pk>/', marketing_lead_detail, name='marketing_lead_detail'),
    path('product/leads/<int:lead_id>/payment/', payment_create, name='payment_create'),
    path('product/schools/<int:branch_id>/renew/', renewal_create, name='renewal_create'),
    path('product/payments/verify/', payment_verify, name='payment_verify'),
    path('product/payments/webhook/', razorpay_webhook, name='razorpay_webhook'),
    path('product/payments/export/', payments_export, name='payments_export'),
    
    path('reading/<slug:slug>/', reading_detail, name='reading_detail'),
    path('spelling-drag-drop/', spelling_drag_drop, name='spelling_drag_drop'),
    path('long-vowel-sound/', long_vowel_sound, name='long_vowel_sound'),
    path('unscramble-activity/', unscramble_activity, name='unscramble_activity'),
    path('expression-group/<slug:slug>/', expression_group_detail, name='expression_group_detail'),
    path('vowel-word/', vowel_word, name='vowel_word'),

    path('vowel-words/<str:type>/', vowel_word_list, name='vowel_word_list'),
    path('sound-activities/<str:position>/<str:level>/', sound_activity_list, name='sound_activity_list'),
    path('blends/<str:level>/', blend_list, name='blend_list'),
    path('blends/detail/<int:blend_id>/', blend_for_list, name='blend_for_list'),
    path('rhyming-words/<str:level>/', rhyming_list, name='rhyming_list'),
    path('tricky-words/<str:level>/', tricky_word_list, name='tricky_word_list'),
    path('phase/<str:phase>/', phase_view, name='phase_view'),
    path('read-listen/<str:level>/', read_listen_list, name='read_listen_list'),
    path('alternative-spelling/<str:level>/', alternative_spelling_list, name='alternative_spelling_list'),
    path('alternative-spelling/detail/<slug:slug>/', alternative_spelling_detail, name='alternative_spelling_detail'),
    path('identify-words/<str:level>/', identify_words_list, name='identify_words_list'),
    path('english-alphabet/', english_alphabet_list, name='english_alphabet_list'),


    path('category/<str:category_slug>/<str:activity_slug>/submit-score/', submit_vocabulary_score, name='submit_vocabulary_score'),
    path('category/<str:category_slug>/<str:activity_slug>/', generic_activity_detail, name='generic_activity_detail'),
    path('grammar/<str:category_slug>/<str:activity_slug>/', gramamr_activity_list, name='gramamr_activity_list'),
    path('grammar/activity/<str:category_slug>/<str:activity_name>/', grammar_activity_detail, name='grammar_activity_detail'),
    path('grammar/activity/<str:category_slug>/<str:activity_name>/submit-score/', submit_score, name='submit_score'),
    path('dragdrop/<str:activity_slug>/', dragdrop_activity_detail, name='dragdrop_activity_detail'),
    path('pick-activity/<str:category_slug>/<str:activity_slug>/', pick_words_activity_detail, name='pick_words_activity_detail'),
]   

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA_FILES:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]