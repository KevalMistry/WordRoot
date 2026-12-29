from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import branch_admin_required
from .forms import BranchLearnerForm
from .models import ActivityProgress, ScoreCard, User


def _require_branch(request):
    branch = getattr(request.user, 'branch', None)
    if branch is None:
        messages.error(request, 'Your account is not assigned to a branch yet. Please contact the super admin.')
        return None
    return branch


def _branch_admin_context(request):
    return {
        'branch': request.user.branch,
        'active_nav': None,
    }


@login_required(login_url='login')
@branch_admin_required
def branch_dashboard(request):
    branch = _require_branch(request)
    if branch is None:
        return render(request, 'branch/no_branch.html', {'active_nav': 'dashboard', 'branch': None})

    learners = User.objects.filter(branch=branch, role=User.Role.LEARNER)
    recent_progress = (
        ActivityProgress.objects.filter(user__branch=branch, user__role=User.Role.LEARNER)
        .select_related('user')
        .order_by('-last_completed_at')[:10]
    )
    recent_scores = (
        ScoreCard.objects.filter(user__branch=branch, user__role=User.Role.LEARNER)
        .select_related('user', 'content_type')
        .order_by('-completed_at')[:10]
    )
    context = _branch_admin_context(request)
    context.update({
        'active_nav': 'dashboard',
        'learner_count': learners.count(),
        'active_learner_count': learners.filter(is_active=True).count(),
        'inactive_learner_count': learners.filter(is_active=False).count(),
        'completed_activity_count': ActivityProgress.objects.filter(user__in=learners).count(),
        'recent_progress': recent_progress,
        'recent_scores': recent_scores,
    })
    return render(request, 'branch/dashboard.html', context)


@login_required(login_url='login')
@branch_admin_required
def branch_learner_list(request):
    branch = _require_branch(request)
    if branch is None:
        return render(request, 'branch/no_branch.html', {'active_nav': 'learners', 'branch': None})

    q = (request.GET.get('q') or '').strip()
    learners = User.objects.filter(branch=branch, role=User.Role.LEARNER).select_related('content_group').annotate(
        completed_count=Count('activity_progress', distinct=True),
        score_count=Count('scorecards', distinct=True),
    ).order_by('username')
    if q:
        learners = learners.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q)
        )
    context = _branch_admin_context(request)
    context.update({
        'active_nav': 'learners',
        'learners': learners,
        'q': q,
    })
    return render(request, 'branch/learner_list.html', context)


@login_required(login_url='login')
@branch_admin_required
def branch_learner_create(request):
    branch = _require_branch(request)
    if branch is None:
        return render(request, 'branch/no_branch.html', {'active_nav': 'learners', 'branch': None})

    if request.method == 'POST':
        form = BranchLearnerForm(request.POST, branch=branch)
        if form.is_valid():
            learner = form.save()
            messages.success(request, f'Learner "{learner.username}" was created.')
            return redirect('branch_learner_list')
    else:
        form = BranchLearnerForm(branch=branch)
    context = _branch_admin_context(request)
    context.update({
        'active_nav': 'learners',
        'form': form,
        'mode': 'create',
    })
    return render(request, 'branch/learner_form.html', context)


def _get_branch_learner_or_404(request, pk):
    return get_object_or_404(User, pk=pk, branch=request.user.branch, role=User.Role.LEARNER)


@login_required(login_url='login')
@branch_admin_required
def branch_learner_edit(request, pk):
    branch = _require_branch(request)
    if branch is None:
        return render(request, 'branch/no_branch.html', {'active_nav': 'learners', 'branch': None})
    learner = _get_branch_learner_or_404(request, pk)
    if request.method == 'POST':
        form = BranchLearnerForm(request.POST, instance=learner, branch=request.user.branch)
        if form.is_valid():
            form.save()
            messages.success(request, f'Learner "{learner.username}" was updated.')
            return redirect('branch_learner_detail', pk=learner.pk)
    else:
        form = BranchLearnerForm(instance=learner, branch=request.user.branch)
    context = _branch_admin_context(request)
    context.update({
        'active_nav': 'learners',
        'form': form,
        'learner': learner,
        'mode': 'edit',
    })
    return render(request, 'branch/learner_form.html', context)


@login_required(login_url='login')
@branch_admin_required
def branch_learner_detail(request, pk):
    branch = _require_branch(request)
    if branch is None:
        return render(request, 'branch/no_branch.html', {'active_nav': 'learners', 'branch': None})
    learner = _get_branch_learner_or_404(request, pk)
    progress_items = learner.activity_progress.all().order_by('-last_completed_at')[:100]
    scorecards = learner.scorecards.select_related('content_type').order_by('-completed_at')[:100]
    context = _branch_admin_context(request)
    context.update({
        'active_nav': 'learners',
        'learner': learner,
        'progress_items': progress_items,
        'scorecards': scorecards,
    })
    return render(request, 'branch/learner_detail.html', context)
