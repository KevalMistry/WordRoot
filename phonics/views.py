from django.shortcuts import render
from phonics.models import Vowel, VowelWord, VowelsAlphabet ,SoundActivity,Blend,BlendFor,Rhyming,RhymingFor,RhymingWord,TrickyWord,Phase,PhaseFor,PhaseWord,ReadAndListen  
from phonics.models import AlternativeSpelling,AlternativeSpellingWord,IdentifyWords,IdentifyWordOption,EnglishAlphabet
from collections import defaultdict
from core.models import Category, ContentGroup
import random
from string import ascii_uppercase
from django.shortcuts import get_object_or_404
# Create your views here.
def vowel_word_list(request, type):
    vowels = Vowel.objects.filter(type=type).prefetch_related('vowel_words')
    vowel_word_list = VowelWord.objects.filter(vowel__type=type)
    
    grouped_words = {}
    for vowel_code, vowel_label in VowelsAlphabet.VOWEL_CHOICES:
        words = VowelsAlphabet.objects.filter(main_type=type, vowel=vowel_code)
        
        
        if words:
            grouped_words[vowel_label] = list(words)


    return render(request, 'phonics/vowel_word_list.html', {
        'vowels': vowels,
        'grouped_words': grouped_words,
        'type': type,
        'vowel_word_list': vowel_word_list,
    })

def sound_activity_list(request, position, level):
    activities = SoundActivity.objects.filter(category__name__iexact=level, type=position)

    activity_options = []
    for activity in activities:
        word = activity.word.strip()
        
        # Use hidden_indexes from the model if available, otherwise skip
        hide_indices = activity.hidden_indexes if activity.hidden_indexes else []
        
        # Validate indices are within word length
        if not hide_indices:
            continue  # Skip if no hidden indices specified
        
        # Filter out invalid indices (out of range)
        valid_indices = [idx for idx in hide_indices if 0 <= idx < len(word)]
        if not valid_indices:
            continue  # Skip if no valid indices
        
        hide_indices = valid_indices

        # Get the letters at hidden indices
        hidden_letters = [word[i].upper() for i in hide_indices]

        # Options: correct letters + 3 wrong options
        wrong_letters = list(set(ascii_uppercase) - set(hidden_letters))
        wrong_options = random.sample(wrong_letters, 3)
        all_options = hidden_letters + wrong_options
        random.shuffle(all_options)

        activity_options.append({
            "activity": activity,
            "hidden_indices": hide_indices,
            "hidden_letters": hidden_letters,
            "options": all_options,
        })

    return render(request, "phonics/sound_activity_list.html", {
        "activity_options": activity_options,
        "position": position,
        "level": level,
    })



def blend_list(request, level):
    """
    Display blends filtered based on user's ContentGroup selections.
    Only shows blends that are selected in the user's content group.
    """
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Filter blends based on level (beginner or intermediate)
            if level.lower() == 'beginner':
                blends = group_content['beginner_blends']
            elif level.lower() == 'intermediate':
                blends = group_content['intermediate_blends']
            else:
                # Fallback to category filter if level doesn't match
                blends = Blend.objects.filter(category__name__iexact=level)
        else:
            # User has no content group, show nothing
            blends = Blend.objects.none()
    else:
        # Show all blends for non-authenticated users (5-min preview)
        blends = Blend.objects.filter(category__name__iexact=level)
    
    return render(request, 'phonics/blend_list.html', {
        'blends': blends,
        'level': level,
    })

def blend_for_list(request, blend_id):
    """
    Display blend groups (BlendFor) for a specific blend.
    Only accessible if the user has access to this blend in their ContentGroup.
    """
    blend = get_object_or_404(Blend, id=blend_id)
    
    # Check if user has access to this blend
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check if blend is in user's content group based on its category
            if blend.category.name.lower() == 'beginner':
                has_access = group_content['beginner_blends'].filter(id=blend.id).exists()
            elif blend.category.name.lower() == 'intermediate':
                has_access = group_content['intermediate_blends'].filter(id=blend.id).exists()
            else:
                has_access = False
            
            if not has_access:
                # User doesn't have access to this blend
                from django.http import Http404
                raise Http404("You don't have access to this blend.")
    
    blend_fors = BlendFor.objects.filter(type=blend).prefetch_related('blend_words')

    blend_data = []
    for blend_for in blend_fors:
        words = list(blend_for.blend_words.all())  # Convert to list to shuffle
        random.shuffle(words)  # Shuffle the list
        blend_data.append({
            'blend_for': blend_for,
            'words': words
        })

    return render(request, 'phonics/blend_for_list.html', {
        'blend': blend,
        'blend_data': blend_data,
    })

def rhyming_list(request, level):
    """
    Display rhyming activities filtered based on user's ContentGroup selections.
    Only shows rhyming activities that are selected in the user's content group.
    """
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Filter rhyming based on level (beginner or intermediate)
            if level.lower() == 'beginner':
                rhyming = group_content['beginner_rhyming']
            elif level.lower() == 'intermediate':
                rhyming = group_content['intermediate_rhyming']
            else:
                # Fallback to category filter if level doesn't match
                rhyming = Rhyming.objects.filter(category__name__iexact=level)
        else:
            # User has no content group, show nothing
            rhyming = Rhyming.objects.none()
    else:
        # Show all rhyming for non-authenticated users (5-min preview)
        rhyming = Rhyming.objects.filter(category__name__iexact=level)
    
    rhyming_for = RhymingFor.objects.filter(type__in=rhyming)
    rhyming_words = RhymingWord.objects.filter(rhyming_for__type__in=rhyming)
    
    return render(request, 'phonics/rhyming_list.html', {
        'rhyming': rhyming,
        'rhyming_for': rhyming_for,
        'rhyming_words': rhyming_words,
        'level': level,
    })

def tricky_word_list(request, level):
    """
    Display tricky words filtered based on user's ContentGroup selections.
    Only shows tricky words that are selected in the user's content group.
    """
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Filter tricky words based on level (beginner or intermediate)
            if level.lower() == 'beginner':
                tricky_words = group_content['beginner_tricky_words']
            elif level.lower() == 'intermediate':
                tricky_words = group_content['intermediate_tricky_words']
            else:
                # Fallback to category filter if level doesn't match
                tricky_words = TrickyWord.objects.filter(category__name__iexact=level)
        else:
            # User has no content group, show nothing
            tricky_words = TrickyWord.objects.none()
    else:
        # Show all tricky words for non-authenticated users (5-min preview)
        tricky_words = TrickyWord.objects.filter(category__name__iexact=level)
    
    return render(request, 'phonics/tricky_word_list.html', {
        'tricky_words': tricky_words,
        'level': level,
    })

def phase_view(request, phase):
    """
    Display phase groups (PhaseFor) and words for a specific phase.
    Only shows PhaseFor objects that are selected in the user's ContentGroup.
    """
    phase_obj = get_object_or_404(Phase, phase=phase)
    
    # Check if user has access to this phase and filter PhaseFor objects
    if request.user.is_authenticated:
        group_content = ContentGroup.get_content_for_user(request.user)
        if group_content:
            # Check if phase is in user's content group based on its category
            if phase_obj.category.name.lower() == 'beginner':
                has_access = group_content['beginner_phases'].filter(id=phase_obj.id).exists()
                # Filter PhaseFor objects to only show selected ones
                selected_phase_groups = group_content['beginner_phase_groups']
                phase_fors = PhaseFor.objects.filter(phase=phase_obj, id__in=selected_phase_groups.values_list('id', flat=True))
            elif phase_obj.category.name.lower() == 'intermediate':
                has_access = group_content['intermediate_phases'].filter(id=phase_obj.id).exists()
                # Filter PhaseFor objects to only show selected ones
                selected_phase_groups = group_content['intermediate_phase_groups']
                phase_fors = PhaseFor.objects.filter(phase=phase_obj, id__in=selected_phase_groups.values_list('id', flat=True))
            else:
                has_access = False
                phase_fors = PhaseFor.objects.none()
            
            if not has_access:
                # User doesn't have access to this phase
                from django.http import Http404
                raise Http404("You don't have access to this phase.")
        else:
            # User has no content group, show nothing
            phase_fors = PhaseFor.objects.none()
    else:
        # For non-authenticated users, show all PhaseFor objects (5-min preview)
        phase_fors = PhaseFor.objects.filter(phase=phase_obj)
    
    phase_words = PhaseWord.objects.filter(phase_for__in=phase_fors)
    return render(request, 'phonics/phase_view.html', {
        'phase': phase_obj,
        'phase_fors': phase_fors,
        'phase_words': phase_words,
    })

def read_listen_list(request, level):
    read_listen = ReadAndListen.objects.filter(category__name__iexact=level)
    return render(request, 'phonics/read_listen_list.html', {
        'read_listen': read_listen,
        'level': level,
    })

def alternative_spelling_list(request, level):
    alternative_spelling = AlternativeSpelling.objects.filter(category__name__iexact=level)
    return render(request, 'phonics/alternative_spelling_list.html', {
        'alternative_spelling': alternative_spelling,
        'level': level,
    })

def alternative_spelling_detail(request, slug):
    alternative_spelling = get_object_or_404(AlternativeSpelling, slug=slug)
    alternative_spelling_words = AlternativeSpellingWord.objects.filter(alternative_spelling=alternative_spelling)
    return render(request, 'phonics/alternative_spelling_detail.html', {
        'alternative_spelling': alternative_spelling,
        'alternative_spelling_words': alternative_spelling_words,
    })

def identify_words_list(request, level):
    identify_words = IdentifyWords.objects.filter(category__name__iexact=level)
    indentidy_options = IdentifyWordOption.objects.filter(identify_word__in=identify_words)
    return render(request, 'phonics/identify_words_list.html', {
        'identify_words': identify_words,
        'indentidy_options': indentidy_options,
        'level': level,
    })  

def english_alphabet_list(request):
    english_alphabet = EnglishAlphabet.objects.all()
    return render(request, 'phonics/english_alphabet_list.html', {
        'english_alphabet': english_alphabet,
    })