from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import GrammarCategory, GrammarActivity,DragDropActivity,PickWordsActivity, GrammarQuestion, GrammarOption
from core.models import Category
from core.models import ScoreCard
import json




def gramamr_activity_list(request, category_slug, activity_slug):
    # Get parent Category first
    parent_category = get_object_or_404(Category, slug=category_slug)
    
    # Find GrammarCategory linked to parent Category and matching title (or slug)
    category = get_object_or_404(
        GrammarCategory,
        category=parent_category,
        title__iexact=activity_slug.replace('-', ' ')
    )
    
    # Get activities under that GrammarCategory
    activities = GrammarActivity.objects.filter(category=category)
    draganddrop = DragDropActivity.objects.filter(category=category)
    pick = PickWordsActivity.objects.filter(category=category)

    return render(request, 'grammar/gramamr_activity_list.html', {
        'category': category,
        'activities': activities,
        'draganddrop': draganddrop,
        'pick':pick,
    })

def grammar_activity_detail(request, category_slug, activity_name):
    grammar_category = get_object_or_404(GrammarCategory, slug=category_slug)

    activity = get_object_or_404(
        GrammarActivity,
        category=grammar_category,
        name__iexact=activity_name.replace('-', ' ')
    )
    
    questions = activity.questions.prefetch_related('options')

    return render(request, 'grammar/grammar_activity_detail.html', {
        'activity': activity,
        'category': grammar_category,
        'questions': questions,
    })


@login_required
@require_http_methods(["POST"])
def submit_score(request, category_slug, activity_name):
    """Handle score submission when user completes a grammar activity."""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'User must be authenticated'}, status=401)
    
    try:
        grammar_category = get_object_or_404(GrammarCategory, slug=category_slug)
        activity = get_object_or_404(
            GrammarActivity,
            category=grammar_category,
            name__iexact=activity_name.replace('-', ' ')
        )
        
        # Parse JSON data from request
        data = json.loads(request.body)
        answers = data.get('answers', {})  # {question_id: option_id}
        
        # Calculate score
        total_questions = len(answers)
        correct_answers = 0
        detailed_answers = {}
        
        for question_id_str, option_id_str in answers.items():
            try:
                question_id = int(question_id_str)
                option_id = int(option_id_str)
                
                # Check if the selected option is correct
                option = GrammarOption.objects.get(id=option_id, question_id=question_id)
                is_correct = option.is_correct
                
                if is_correct:
                    correct_answers += 1
                
                detailed_answers[question_id] = {
                    'option_id': option_id,
                    'is_correct': is_correct
                }
            except (ValueError, GrammarOption.DoesNotExist):
                continue
        
        # Calculate percentage
        score_percentage = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        # Create ScoreCard entry
        scorecard = ScoreCard.objects.create(
            user=request.user,
            activity=activity,
            total_questions=total_questions,
            correct_answers=correct_answers,
            score_percentage=round(score_percentage, 2),
            answers=detailed_answers
        )
        
        return JsonResponse({
            'success': True,
            'scorecard_id': scorecard.id,
            'total_questions': total_questions,
            'correct_answers': correct_answers,
            'score_percentage': float(score_percentage),
            'message': 'Score saved successfully!'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
def dragdrop_activity_detail(request, activity_slug):
    activity = get_object_or_404(DragDropActivity, slug=activity_slug)
    types = activity.dragdroptype_set.prefetch_related('words')
    return render(request, 'grammar/dragdrop_activity_detail.html', {
        'activity': activity,
        'types': types,
    })

def pick_words_activity_detail(request, category_slug, activity_slug):
    category = GrammarCategory.objects.get(slug=category_slug)
    activity = PickWordsActivity.objects.get(category=category, title__iexact=activity_slug.replace('-', ' '))
    sentences = activity.sentences.all().prefetch_related('words')
    
    return render(request, 'grammar/pick_words_activity_detail.html', {
        'category': category,
        'activity': activity,
        'sentences': sentences,
    })