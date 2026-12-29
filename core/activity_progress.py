from .models import ActivityProgress


ACTIVITY_TRAIL_CATEGORIES = {
    'reading_detail': 'reading',
    'read_listen_list': 'reading',
    'spelling_drag_drop': 'word-play',
    'long_vowel_sound': 'word-play',
    'unscramble_activity': 'word-play',
    'expression_group_detail': 'word-play',
    'vowel_word': 'word-play',
    'vowel_word_list': 'phonics',
    'sound_activity_list': 'phonics',
    'blend_for_list': 'phonics',
    'rhyming_list': 'phonics',
    'tricky_word_list': 'phonics',
    'phase_view': 'phonics',
    'alternative_spelling_detail': 'phonics',
    'identify_words_list': 'phonics',
    'english_alphabet_list': 'phonics',
    'generic_activity_detail': 'word-play',
    'grammar_activity_detail': 'grammar',
    'dragdrop_activity_detail': 'grammar',
    'pick_words_activity_detail': 'grammar',
}

LEARNING_ACTIVITY_URL_NAMES = frozenset(ACTIVITY_TRAIL_CATEGORIES)


def record_activity_progress(user, activity_path):
    progress, created = ActivityProgress.objects.get_or_create(
        user=user,
        activity_path=activity_path,
    )
    if not created:
        progress.save(update_fields=['last_completed_at'])
    return progress
