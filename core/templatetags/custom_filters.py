from django import template
import random
import re

register = template.Library()


@register.filter
def learner_label(value):
    label = " ".join(str(value or "").replace("_", " ").split())
    phase_match = re.fullmatch(r"(?:phase\s*)?wordlist\s*(\d+)", label, re.IGNORECASE)
    if phase_match:
        return f"Phase {phase_match.group(1)}"
    if label.islower() or label.isupper():
        return label.title()
    return label


@register.filter
def shuffle(value):
    """Shuffles a list in place."""
    temp_list = list(value)  # Make a copy
    random.shuffle(temp_list)
    return temp_list

@register.filter
def get(obj, key):
    """Returns the value for a given key from a dictionary."""
    return obj.get(key, [])

@register.filter
def filter(queryset, field):
    """Groups queryset items by a specified field into a dictionary."""
    result = {}
    for item in queryset:
        key = getattr(item, field)
        if key not in result:
            result[key] = []
        result[key].append(item)
    return result
@register.filter
def random_indices(length, count=2):
    try:
        length = int(length)
    except (TypeError, ValueError):
        return []
    if length <= count:
        return list(range(length))
    return random.sample(range(length), count)

@register.simple_tag
def replace_indices(word, indices, replacement='_'):
    word_list = list(word)
    for index in indices:
        if 0 <= index < len(word_list):
            word_list[index] = replacement
    return ''.join(word_list)

@register.simple_tag
def letters_at_indices(word, indices):
    return [word[i] for i in indices if 0 <= i < len(word)]

@register.filter
def make_range(value):
    try:
        return range(int(value))
    except Exception:
        return range(0)

@register.filter
def split(value, delimiter):
    return value.split(delimiter)

@register.filter
def filter_word(queryset, word):
    return queryset.filter(word__iexact=word).exists()

@register.filter
def get_words_for_letter(queryset, letter):
    return queryset.filter(letter__iexact=letter)

@register.filter
def filter_by_phase_for(queryset, phase_for_object):
    """
    Filters a queryset of word objects by a specific phase_for object.
    Assumes 'queryset' contains objects with a 'phase_for' ForeignKey field.
    """
    if not queryset or not phase_for_object:
        return []
    return queryset.filter(phase_for=phase_for_object).order_by('word')

@register.filter
def filter_by_rhyme_type(queryset, rhyming_type_obj):
    """
    Filters a queryset of RhymingFor or RhymingWord objects by a specific Rhyming object (the 'type').
    Assumes:
    - If queryset is RhymingFor, it has a ForeignKey named 'type' pointing to Rhyming.
    - If queryset is RhymingWord (implied), it has a ForeignKey named 'rhyming_for'
      which then has a ForeignKey named 'type' pointing to Rhyming.
    """
    if not queryset or not rhyming_type_obj:
        return []

    model_name = queryset.model.__name__

    if model_name == 'RhymingFor':
        # Filter RhymingFor objects directly by their 'type' ForeignKey
        return queryset.filter(type=rhyming_type_obj).order_by('name')
    elif model_name == 'RhymingWord':
        # Filter RhymingWord objects through their 'rhyming_for' ForeignKey
        # and then through RhymingFor's 'type' ForeignKey
        return queryset.filter(rhyming_for__type=rhyming_type_obj).order_by('word') # Assuming RhymingWord has a 'word' field
    else:
        # Fallback for unexpected models
        return queryset.none()
    
@register.filter
def in_list(value, the_list):
    """
    Usage: {% if value|in_list:list %} ... {% endif %}
    """
    if the_list is None:
        return False
    return value in the_list

@register.simple_tag
def get_visible_readings(category, user_readings):
    """
    Returns readings from a category that are in the user_readings list.
    Usage: {% get_visible_readings category user_readings as visible_readings %}
    """
    if user_readings is None:
        return category.reading_set.all()
    return [reading for reading in category.reading_set.all() if reading in user_readings]