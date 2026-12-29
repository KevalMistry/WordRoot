from django.shortcuts import render, redirect
from django.contrib import messages
from .models import SpellingGroup,SpellingType,LongVowelSound,UnscrambleActivity,ExpressionGroup,ExpressionObject,ExpressionOption,VowelWord
import random
from django.shortcuts import render
from django.db.models import Prefetch
from core.models import ContentGroup

def spelling_drag_drop(request):
    # Check if user has access to spelling groups
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if not group_content or not group_content['spelling_groups'].exists():
            messages.error(request, "You don't have access to this activity.")
            return redirect('index')
        # Filter spelling groups to only those the user has access to
        allowed_spelling_groups = group_content['spelling_groups']
        spelling_groups_queryset = SpellingGroup.objects.filter(
            id__in=allowed_spelling_groups.values_list('id', flat=True)
        ).prefetch_related(
            Prefetch('spelling_types', queryset=SpellingType.objects.prefetch_related('words'))
        )
    else:
        # For non-authenticated users (5-min preview), show all
        spelling_groups_queryset = SpellingGroup.objects.prefetch_related(
            Prefetch('spelling_types', queryset=SpellingType.objects.prefetch_related('words'))
        ).all()

    # Prepare a new list of dictionaries for the template context.
    # Each dictionary will contain the SpellingGroup object itself,
    # its associated SpellingType objects, and a flattened, shuffled list of all its words.
    context_spelling_groups = []

    for group in spelling_groups_queryset:
        all_words_for_group = []
        for stype in group.spelling_types.all():
            for word_obj in stype.words.all():
                all_words_for_group.append({
                    'id': word_obj.id,
                    'word': word_obj.word,
                    'spelling_type_id': stype.id, # Store the ID of the correct spelling type for this word
                })
        
        # Shuffle the words collected for the current group
        random.shuffle(all_words_for_group)

        context_spelling_groups.append({
            'group_obj': group, # The actual SpellingGroup instance
            'spelling_types': group.spelling_types.all(), # The related SpellingType instances for this group
            'all_words_shuffled': all_words_for_group, # The flattened and shuffled list of words
        })

    return render(request, 'activity/spelling_drag_drop.html', {
        'spelling_groups_data': context_spelling_groups, # Pass the prepared data to the template
    })

def long_vowel_sound(request):
    # Check if user has access to long vowel sounds
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if not group_content or not group_content['long_vowel_sounds'].exists():
            messages.error(request, "You don't have access to this activity.")
            return redirect('index')
        # Filter to only long vowel sounds the user has access to
        long_vowel_sounds = group_content['long_vowel_sounds']
    else:
        # For non-authenticated users (5-min preview), show all
        long_vowel_sounds = LongVowelSound.objects.all()
    
    return render(request, 'activity/long_vowel_sound.html', {
        'long_vowel_sounds': long_vowel_sounds,
    })
        
def unscramble_activity(request):
    # Check if user has access to unscramble activities
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if not group_content or not group_content['unscramble_activities'].exists():
            messages.error(request, "You don't have access to this activity.")
            return redirect('index')
        # Filter to only unscramble activities the user has access to
        unscramble_activities = group_content['unscramble_activities']
    else:
        # For non-authenticated users (5-min preview), show all
        unscramble_activities = UnscrambleActivity.objects.all()
    
    return render(request, 'activity/unscramble_activity.html', {
        'unscramble_activities': unscramble_activities,
    })

def expression_group_detail(request, slug):
    # Check if user has access to expression groups
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if not group_content or not group_content['expression_groups'].exists():
            messages.error(request, "You don't have access to this activity.")
            return redirect('index')
        # Check if the specific expression group is in user's allowed groups
        try:
            expression_group = ExpressionGroup.objects.get(slug=slug)
            if expression_group not in group_content['expression_groups']:
                messages.error(request, "You don't have access to this expression group.")
                return redirect('index')
        except ExpressionGroup.DoesNotExist:
            messages.error(request, "Expression group not found.")
            return redirect('index')
    else:
        # For non-authenticated users (5-min preview), show all
        try:
            expression_group = ExpressionGroup.objects.get(slug=slug)
        except ExpressionGroup.DoesNotExist:
            messages.error(request, "Expression group not found.")
            return redirect('index')
    
    return render(request, 'activity/expression_group_detail.html', {
        'expression_group': expression_group,
    })

def vowel_word(request):
    # Check if user has access to long vowel sounds (vowel words are related)
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if not group_content or not group_content['long_vowel_sounds'].exists():
            messages.error(request, "You don't have access to this activity.")
            return redirect('index')
        # For vowel words, we show all since they're related to long vowel sounds
        # In the future, you might want to add a specific vowel_words field to ContentGroup
        vowel_words = list(VowelWord.objects.all())
    else:
        # For non-authenticated users (5-min preview), show all
        vowel_words = list(VowelWord.objects.all())
    
    random.shuffle(vowel_words)
    return render(request, 'activity/vowel_word.html', {
        'vowel_words': vowel_words,
    })
