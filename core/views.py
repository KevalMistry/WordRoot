from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.contrib import messages
from django.http import HttpResponseBadRequest, JsonResponse
from django.urls import Resolver404, resolve, reverse
from django.views.decorators.http import require_POST
from .activity_progress import (
    ACTIVITY_TRAIL_CATEGORIES,
    LEARNING_ACTIVITY_URL_NAMES,
    record_activity_progress,
)
from .middleware import WEBSITE_TOUR_PREVIEW_SESSION_KEY
from .models import ActivityProgress, Blog, Testimonial, Category, VideoCourse
from reading.models import Reading
from vocabulary.models import GenericActivity
from grammar.models import GrammarCategory
import random

def index_view(request):
    testimonials = Testimonial.objects.all().order_by('-created_at')
    home_videos = VideoCourse.objects.filter(is_published=True).order_by('display_order', '-created_at')
    home_blogs = Blog.objects.all().order_by('-created_at')
    
    # Get random activities for each section
    featured_activities = []
    
    # 1. Random Reading activity
    reading = Reading.objects.filter(category__reading__isnull=False).distinct().order_by('?').first()
    if reading:
        featured_activities.append({
            'title': reading.name,
            'description': f'Explore reading comprehension',
            'url': reverse('reading_detail', kwargs={'slug': reading.slug}),
            'icon': 'fas fa-book-open',
            'color': '#FF6B6B',
            'type': 'Reading'
        })
    
    # 2. Random Vocabulary activity
    vocab_activity = GenericActivity.objects.filter(
        category__activities__isnull=False
    ).distinct().select_related('category').order_by('?').first()
    if vocab_activity:
        featured_activities.append({
            'title': vocab_activity.title,
            'description': 'Build your vocabulary skills',
            'url': reverse('generic_activity_detail', kwargs={
                'category_slug': vocab_activity.category.slug,
                'activity_slug': vocab_activity.title.lower().replace(' ', '-')
            }),
            'icon': 'fas fa-comments',
            'color': '#4ECDC4',
            'type': 'Vocabulary'
        })
    
    # 3. Random Grammar activity
    grammar_category = GrammarCategory.objects.filter(
        category__grammar_categories__isnull=False
    ).distinct().select_related('category').order_by('?').first()
    if grammar_category:
        featured_activities.append({
            'title': grammar_category.title,
            'description': 'Master grammar concepts',
            'url': reverse('gramamr_activity_list', kwargs={
                'category_slug': grammar_category.category.slug,
                'activity_slug': grammar_category.title.lower().replace(' ', '-')
            }),
            'icon': 'fas fa-pencil-alt',
            'color': '#95E1D3',
            'type': 'Grammar'
        })
    
    # 4. Random Phonics activity - Mix of different types
    phonics_options = [
        {
            'title': 'Short Vowel Words',
            'description': 'Practice short vowel sounds',
            'url': reverse('vowel_word_list', kwargs={'type': 'short'}),
            'icon': 'fas fa-font',
            'color': '#F38181',
            'type': 'Phonics'
        },
        {
            'title': 'Long Vowel Words',
            'description': 'Practice long vowel sounds',
            'url': reverse('vowel_word_list', kwargs={'type': 'long'}),
            'icon': 'fas fa-font',
            'color': '#F38181',
            'type': 'Phonics'
        },
        {
            'title': 'Beginner Blends',
            'description': 'Learn letter blends',
            'url': reverse('blend_list', kwargs={'level': 'beginner'}),
            'icon': 'fas fa-spell-check',
            'color': '#AA96DA',
            'type': 'Phonics'
        },
        {
            'title': 'Rhyming Words',
            'description': 'Discover rhyming patterns',
            'url': reverse('rhyming_list', kwargs={'level': 'beginner'}),
            'icon': 'fas fa-music',
            'color': '#FCBAD3',
            'type': 'Phonics'
        },
        {
            'title': 'Tricky Words',
            'description': 'Master challenging words',
            'url': reverse('tricky_word_list', kwargs={'level': 'beginner'}),
            'icon': 'fas fa-puzzle-piece',
            'color': '#FFFFD2',
            'type': 'Phonics'
        },
    ]
    featured_activities.append(random.choice(phonics_options))
    
    # Shuffle the activities for variety
    random.shuffle(featured_activities)
    
    context = {
        'title': 'Home',
        'testimonials': testimonials,
        'featured_activities': featured_activities,
        'home_videos': home_videos,
        'home_blogs': home_blogs,
        'completed_activity_count': (
            ActivityProgress.objects.filter(user=request.user).count()
            if request.user.is_authenticated else 0
        ),
    }
    return render(request, 'index.html', context)

def about_view(request):
    context = {
        'title': 'About',
    }
    return render(request, 'about.html', context)

def blog_list(request):
    return redirect('/#blogs')

def blog_detail(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    return render(request, 'blog_detail.html', {'blog': blog})

def video_course_list(request):
    return redirect('/#video-courses')


def custom_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')  # or wherever
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'accounts/login.html')


@login_required(login_url='login')
@require_POST
def save_activity_progress(request):
    try:
        activity_path = signing.loads(
            request.POST.get('activity_token', ''),
            salt='activity-progress',
        )
    except signing.BadSignature:
        return HttpResponseBadRequest('Invalid activity token.')

    if (
        not activity_path
        or len(activity_path) > 500
        or not activity_path.startswith('/')
        or activity_path.startswith('//')
        or '?' in activity_path
        or '#' in activity_path
    ):
        return HttpResponseBadRequest('Invalid activity path.')

    try:
        match = resolve(activity_path)
    except Resolver404:
        return HttpResponseBadRequest('Unknown activity.')

    if match.url_name not in LEARNING_ACTIVITY_URL_NAMES:
        return HttpResponseBadRequest('Progress can only be saved for learning activities.')

    record_activity_progress(request.user, activity_path)

    return redirect(activity_path)


@login_required(login_url='login')
@require_POST
def mark_website_tour_prompted(request):
    if not request.user.website_tour_prompted:
        request.user.website_tour_prompted = True
        request.user.save(update_fields=['website_tour_prompted'])
    return JsonResponse({'saved': True})


@require_POST
def register_website_tour_previews(request):
    if request.user.is_authenticated:
        return JsonResponse({'saved': True})

    preview_paths = request.session.get(WEBSITE_TOUR_PREVIEW_SESSION_KEY, {})
    if not isinstance(preview_paths, dict):
        preview_paths = {}

    for path in request.POST.getlist('activity_paths'):
        if (
            not path
            or len(path) > 500
            or not path.startswith('/')
            or path.startswith('//')
            or '?' in path
            or '#' in path
        ):
            return HttpResponseBadRequest('Invalid tour preview path.')

        try:
            match = resolve(path)
        except Resolver404:
            return HttpResponseBadRequest('Unknown tour preview activity.')

        trail = ACTIVITY_TRAIL_CATEGORIES.get(match.url_name)
        if not trail:
            return HttpResponseBadRequest('Tour previews must be learning activities.')

        registered_path = preview_paths.get(trail)
        if registered_path and registered_path != path:
            return HttpResponseBadRequest('Only one tour preview is allowed per trail.')
        preview_paths[trail] = path

    request.session[WEBSITE_TOUR_PREVIEW_SESSION_KEY] = preview_paths
    return JsonResponse({'saved': True})
    
import json
from django.core.mail import send_mail
from django.conf import settings as django_settings

def contact_us_view(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)
    '''
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, Exception):
        return JsonResponse({'success': False, 'error': 'Invalid data sent.'}, status=400)
    '''
    
    name    = request.POST.get('name', '').strip()
    phone   = request.POST.get('phone', '').strip()
    email   = request.POST.get('email', '').strip()
    grade   = request.POST.get('grade', '').strip()
    message = request.POST.get('message', '').strip()

    #if not name or not phone:
    #    return JsonResponse({'success': False, 'error': 'Name and phone are required.'+name+phone}, status=400)

    subject = f"New Contact Enquiry from WordRoots — {name}"

    body = f"""
You have received a new contact enquiry from the WordRoots website.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  CONTACT DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Name         : {name}
  Phone        : {phone}
  Email        : {email if email else 'Not provided'}
  Child's Grade: {grade if grade else 'Not specified'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  MESSAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  {message if message else 'No message provided.'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
This email was sent from the WordRoots website contact form.
    """

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=django_settings.EMAIL_HOST_USER,
            recipient_list=[django_settings.CONTACT_FORM_RECIPIENT],
            fail_silently=False,
        )
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': f'Failed to send email: {str(e)}'}, status=500)