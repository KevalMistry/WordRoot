# core/context_processors.py
from .activity_progress import LEARNING_ACTIVITY_URL_NAMES
from .models import ActivityProgress, Category, ContentGroup
from django.core import signing
from activity.models import ExpressionGroup
from phonics.models import Phase, SoundActivity, Blend, Rhyming, TrickyWord, AlternativeSpelling, IdentifyWords, BlendFor, RhymingFor, PhaseFor
from reading.models import Reading


def activity_progress_context(request):
    match = getattr(request, 'resolver_match', None)
    is_learning_activity_page = bool(
        match and match.url_name in LEARNING_ACTIVITY_URL_NAMES
    )
    saved = False
    progress_token = ''
    if is_learning_activity_page and request.user.is_authenticated:
        saved = ActivityProgress.objects.filter(
            user=request.user,
            activity_path=request.path,
        ).exists()
        progress_token = signing.dumps(request.path, salt='activity-progress')

    return {
        'is_learning_activity_page': is_learning_activity_page,
        'activity_progress_saved': saved,
        'activity_progress_token': progress_token,
    }

def categories_processor(request):
    user_readings = None
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content and group_content['readings'].exists():
            user_readings = group_content['readings']
            categories = Category.objects.filter(
                reading__in=user_readings
            ).distinct().prefetch_related('reading_set')
        elif group_content and group_content['categories'].exists():
            categories = group_content['categories'].filter(reading__isnull=False).distinct().prefetch_related('reading_set')
        else:
            categories = Category.objects.none()
    else:
        # Show all reading categories for non-authenticated users (5-min preview)
        categories = Category.objects.filter(reading__isnull=False).distinct().prefetch_related('reading_set')

    return {
        'header_categories': categories,
        'user_readings': user_readings,
    }


def expression_groups(request):
    """
    Returns expression groups that the user has access to.
    For non-authenticated users, returns all groups (5-min preview).
    """
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content and group_content['expression_groups'].exists():
            return {
                'expression_groups': group_content['expression_groups']
            }
        else:
            return {
                'expression_groups': ExpressionGroup.objects.none()
            }
    else:
        # Show all expression groups for non-authenticated users (5-min preview)
        return {
            'expression_groups': ExpressionGroup.objects.all()
        }

def phases(request):
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content and group_content['beginner_phases'].exists():
            phases = group_content['beginner_phases']
        else:
            phases = Phase.objects.none()
    else:
        # Show all phases for non-authenticated users (5-min preview)
        phases = Phase.objects.all()
    return {
        'phases': phases
    }
def activities(request):
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content and group_content['activities'].exists():
            categories = Category.objects.filter(
                activities__in=group_content['activities']
            ).distinct().prefetch_related('activities')
        elif group_content and group_content['categories'].exists():
            categories = group_content['categories'].filter(activities__isnull=False).distinct().prefetch_related('activities')
        else:
            categories = Category.objects.none()
    else:
        # Show all vocabulary categories for non-authenticated users (5-min preview)
        categories = Category.objects.filter(activities__isnull=False).distinct().prefetch_related('activities')
    return {'categories': categories}


def grammar_categories(request):
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content and group_content['grammar_categories'].exists():
            categories = Category.objects.filter(
                grammar_categories__in=group_content['grammar_categories']
            ).distinct().prefetch_related('grammar_categories')
        elif group_content and group_content['categories'].exists():
            categories = group_content['categories'].filter(grammar_categories__isnull=False).distinct().prefetch_related('grammar_categories')
        else:
            categories = Category.objects.none()
    else:
        # Show all grammar categories for non-authenticated users (5-min preview)
        categories = Category.objects.filter(grammar_categories__isnull=False).distinct().prefetch_related('grammar_categories')
    return {'gcategories': categories}
def phonics_access_levels(request):
    allowed = []
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check if user has any beginner or intermediate content
            if (group_content['beginner_sound_activities'].exists() or 
                group_content['beginner_blends'].exists() or 
                group_content['beginner_rhyming'].exists() or
                group_content['beginner_tricky_words'].exists() or
                group_content['beginner_phases'].exists() or
                group_content['categories'].filter(slug='beginner').exists()):
                allowed.append('beginner')
            if (group_content['intermediate_sound_activities'].exists() or 
                group_content['intermediate_blends'].exists() or 
                group_content['intermediate_rhyming'].exists() or
                group_content['intermediate_tricky_words'].exists() or
                group_content['intermediate_alternative_spellings'].exists() or
                group_content['intermediate_identify_words'].exists() or
                group_content['categories'].filter(slug='intermediate').exists()):
                allowed.append('intermediate')
    else:
        # Show all phonics levels for non-authenticated users (5-min preview)
        allowed = ['beginner', 'intermediate']
    return {'phonics_levels': allowed}

def has_any_activity(request):
    show_listening_menu = False
    activity_menu_items = {
        'spelling_groups': False,
        'unscramble_activities': False,
        'expression_groups': False,
        'long_vowel_sounds': False,
    }

    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check if user has access to any activity items
            if (group_content['spelling_groups'].exists() or 
                group_content['unscramble_activities'].exists() or 
                group_content['expression_groups'].exists() or 
                group_content['long_vowel_sounds'].exists() or
                group_content['categories'].filter(name='activity').exists()):
                show_listening_menu = True
            
            # Set individual menu item flags
            activity_menu_items['spelling_groups'] = group_content['spelling_groups'].exists()
            activity_menu_items['unscramble_activities'] = group_content['unscramble_activities'].exists()
            activity_menu_items['expression_groups'] = group_content['expression_groups'].exists()
            activity_menu_items['long_vowel_sounds'] = group_content['long_vowel_sounds'].exists()
    else:
        # Show listening menu for non-authenticated users (5-min preview)
        show_listening_menu = Category.objects.filter(name='activity').exists()
        # Show all items for preview
        activity_menu_items = {
            'spelling_groups': True,
            'unscramble_activities': True,
            'expression_groups': True,
            'long_vowel_sounds': True,
        }

    return {
        'show_listening_menu': show_listening_menu,
        'activity_menu_items': activity_menu_items
    }

def phonics_menu_items(request):
    """
    Returns a dictionary indicating which phonics menu items should be shown
    based on user's specific item access for each level (beginner/intermediate)
    """
    phonics_items = {
        'beginner': {
            'short_vowel': False,
            'long_vowel': False,
            'beginning_sound': False,
            'middle_sound': False,
            'ending_sound': False,
            'blends': False,
            'rhyming': False,
            'english_alphabet': False,
            'tricky_words': False,
            'phases': False,
        },
        'intermediate': {
            'short_vowel': False,
            'long_vowel': False,
            'beginning_sound': False,
            'middle_sound': False,
            'ending_sound': False,
            'blends': False,
            'rhyming': False,
            'tricky_words': False,
            'alternative_spelling': False,
            'identify_words': False,
        }
    }
    
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check beginner level items
            if group_content['beginner_sound_activities'].exists():
                beginner_sounds = group_content['beginner_sound_activities']
                phonics_items['beginner']['beginning_sound'] = beginner_sounds.filter(type='beginning').exists()
                phonics_items['beginner']['middle_sound'] = beginner_sounds.filter(type='middle').exists()
                phonics_items['beginner']['ending_sound'] = beginner_sounds.filter(type='ending').exists()
            
            if group_content['beginner_blends'].exists():
                phonics_items['beginner']['blends'] = True
            
            if group_content['beginner_rhyming'].exists():
                phonics_items['beginner']['rhyming'] = True
            
            if group_content['beginner_tricky_words'].exists():
                phonics_items['beginner']['tricky_words'] = True
            
            if group_content['beginner_phases'].exists():
                phonics_items['beginner']['phases'] = True
            
            if group_content['categories'].filter(slug='beginner').exists():
                phonics_items['beginner']['short_vowel'] = True
                phonics_items['beginner']['long_vowel'] = True
                phonics_items['beginner']['english_alphabet'] = True
            
            # Check intermediate level items
            if group_content['intermediate_sound_activities'].exists():
                intermediate_sounds = group_content['intermediate_sound_activities']
                phonics_items['intermediate']['beginning_sound'] = intermediate_sounds.filter(type='beginning').exists()
                phonics_items['intermediate']['middle_sound'] = intermediate_sounds.filter(type='middle').exists()
                phonics_items['intermediate']['ending_sound'] = intermediate_sounds.filter(type='ending').exists()
            
            if group_content['intermediate_blends'].exists():
                phonics_items['intermediate']['blends'] = True
            
            if group_content['intermediate_rhyming'].exists():
                phonics_items['intermediate']['rhyming'] = True
            
            if group_content['intermediate_tricky_words'].exists():
                phonics_items['intermediate']['tricky_words'] = True
            
            if group_content['intermediate_alternative_spellings'].exists():
                phonics_items['intermediate']['alternative_spelling'] = True
            
            if group_content['intermediate_identify_words'].exists():
                phonics_items['intermediate']['identify_words'] = True
            
            if group_content['categories'].filter(slug='intermediate').exists():
                phonics_items['intermediate']['short_vowel'] = True
                phonics_items['intermediate']['long_vowel'] = True
    
    else:
        # For non-authenticated users, show all items (5-min preview)
        beginner_category = Category.objects.filter(slug='beginner').first()
        if beginner_category:
            phonics_items['beginner']['short_vowel'] = True
            phonics_items['beginner']['long_vowel'] = True
            phonics_items['beginner']['beginning_sound'] = SoundActivity.objects.filter(category=beginner_category, type='beginning').exists()
            phonics_items['beginner']['middle_sound'] = SoundActivity.objects.filter(category=beginner_category, type='middle').exists()
            phonics_items['beginner']['ending_sound'] = SoundActivity.objects.filter(category=beginner_category, type='ending').exists()
            phonics_items['beginner']['blends'] = Blend.objects.filter(category=beginner_category).exists()
            phonics_items['beginner']['rhyming'] = Rhyming.objects.filter(category=beginner_category).exists()
            phonics_items['beginner']['english_alphabet'] = True
            phonics_items['beginner']['tricky_words'] = TrickyWord.objects.filter(category=beginner_category).exists()
            phonics_items['beginner']['phases'] = Phase.objects.filter(category=beginner_category).exists()
        
        intermediate_category = Category.objects.filter(slug='intermediate').first()
        if intermediate_category:
            phonics_items['intermediate']['short_vowel'] = True
            phonics_items['intermediate']['long_vowel'] = True
            phonics_items['intermediate']['beginning_sound'] = SoundActivity.objects.filter(category=intermediate_category, type='beginning').exists()
            phonics_items['intermediate']['middle_sound'] = SoundActivity.objects.filter(category=intermediate_category, type='middle').exists()
            phonics_items['intermediate']['ending_sound'] = SoundActivity.objects.filter(category=intermediate_category, type='ending').exists()
            phonics_items['intermediate']['blends'] = Blend.objects.filter(category=intermediate_category).exists()
            phonics_items['intermediate']['rhyming'] = Rhyming.objects.filter(category=intermediate_category).exists()
            phonics_items['intermediate']['tricky_words'] = TrickyWord.objects.filter(category=intermediate_category).exists()
            phonics_items['intermediate']['alternative_spelling'] = AlternativeSpelling.objects.filter(category=intermediate_category).exists()
            phonics_items['intermediate']['identify_words'] = IdentifyWords.objects.filter(category=intermediate_category).exists()
    
    return {'phonics_menu_items': phonics_items}

def menu_sections_visibility(request):
    """
    Determines which menu sections should be visible based on user's content access.
    Returns flags for each main menu section.
    """
    show_reading = False
    show_vocabulary = False
    show_grammar = False
    show_phonics = False
    show_activities = False
    
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check Reading and Listening access
            if group_content['readings'].exists():
                show_reading = True
            elif group_content['categories'].exists():
                # Check if any category has readings
                categories_with_readings = group_content['categories'].filter(reading__isnull=False)
                if categories_with_readings.exists():
                    show_reading = True
            
            # Check Vocabulary access
            if (group_content['activities'].exists() or 
                (group_content['categories'].exists() and 
                 group_content['categories'].filter(activities__isnull=False).exists())):
                show_vocabulary = True
            
            # Check Grammar access - only show if grammar_categories are explicitly assigned
            if group_content['grammar_categories'].exists():
                show_grammar = True
            
            # Check Phonics access (beginner or intermediate)
            if (group_content['beginner_sound_activities'].exists() or 
                group_content['beginner_blends'].exists() or 
                group_content['beginner_rhyming'].exists() or
                group_content['beginner_tricky_words'].exists() or
                group_content['beginner_phases'].exists() or
                group_content['categories'].filter(slug='beginner').exists() or
                group_content['intermediate_sound_activities'].exists() or 
                group_content['intermediate_blends'].exists() or 
                group_content['intermediate_rhyming'].exists() or
                group_content['intermediate_tricky_words'].exists() or
                group_content['intermediate_alternative_spellings'].exists() or
                group_content['intermediate_identify_words'].exists() or
                group_content['categories'].filter(slug='intermediate').exists()):
                show_phonics = True
            
            # Check Activities access
            if (group_content['spelling_groups'].exists() or 
                group_content['unscramble_activities'].exists() or 
                group_content['expression_groups'].exists() or 
                group_content['long_vowel_sounds'].exists() or
                group_content['categories'].filter(name='activity').exists()):
                show_activities = True
    else:
        # For non-authenticated users, show all sections (5-min preview)
        show_reading = Category.objects.filter(reading__isnull=False).exists()
        show_vocabulary = Category.objects.filter(activities__isnull=False).exists()
        show_grammar = Category.objects.filter(grammar_categories__isnull=False).exists()
        show_phonics = True  # Show phonics for preview
        show_activities = Category.objects.filter(name='activity').exists()
    
    return {
        'show_reading_menu': show_reading,
        'show_vocabulary_menu': show_vocabulary,
        'show_grammar_menu': show_grammar,
        'show_phonics_menu': show_phonics,
        'show_activities_menu': show_activities,
    }


def get_filtered_group_queryset(content_group, field_name):

    """
    Helper function to filter group querysets based on selected individual items.
    Used in admin forms to restrict group fields to only show groups for selected items.
    
    Args:
        content_group: ContentGroup instance (can be None for new objects)
        field_name: Name of the group field to filter (e.g., 'beginner_blend_groups')
    
    Returns:
        Filtered queryset or None if no filtering needed
    """
    beginner_category = Category.objects.filter(slug='beginner').first()
    intermediate_category = Category.objects.filter(slug='intermediate').first()
    
    if not content_group or not content_group.pk:
        # For new objects, return None to use default queryset
        return None
    
    # Beginner level group fields
    if field_name == 'beginner_blend_groups':
        selected_blends = list(content_group.beginner_blends.all())
        if selected_blends:
            return BlendFor.objects.filter(type__in=selected_blends)
        elif beginner_category:
            return BlendFor.objects.filter(type__category=beginner_category)
    
    elif field_name == 'beginner_rhyming_groups':
        selected_rhymings = list(content_group.beginner_rhyming.all())
        if selected_rhymings:
            return RhymingFor.objects.filter(type__in=selected_rhymings)
        elif beginner_category:
            return RhymingFor.objects.filter(type__category=beginner_category)
    
    elif field_name == 'beginner_phase_groups':
        selected_phases = list(content_group.beginner_phases.all())
        if selected_phases:
            return PhaseFor.objects.filter(phase__in=selected_phases)
        elif beginner_category:
            return PhaseFor.objects.filter(phase__category=beginner_category)
    
    # Intermediate level group fields
    elif field_name == 'intermediate_blend_groups':
        selected_blends = list(content_group.intermediate_blends.all())
        if selected_blends:
            return BlendFor.objects.filter(type__in=selected_blends)
        elif intermediate_category:
            return BlendFor.objects.filter(type__category=intermediate_category)
    
    elif field_name == 'intermediate_rhyming_groups':
        selected_rhymings = list(content_group.intermediate_rhyming.all())
        if selected_rhymings:
            return RhymingFor.objects.filter(type__in=selected_rhymings)
        elif intermediate_category:
            return RhymingFor.objects.filter(type__category=intermediate_category)
    
    elif field_name == 'intermediate_phase_groups':
        selected_phases = list(content_group.intermediate_phases.all())
        if selected_phases:
            return PhaseFor.objects.filter(phase__in=selected_phases)
        elif intermediate_category:
            return PhaseFor.objects.filter(phase__category=intermediate_category)
    
    return None

