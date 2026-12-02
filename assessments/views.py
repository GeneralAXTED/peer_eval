from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from courses.models import Assignment
from .forms import FlagReviewForm, ReviewForm, SubmissionForm
from .models import CriterionScore, Review, ReviewAssignment, Submission
from .services import GradingService, MatchingService


@login_required
def submit_work(request, assignment_pk):
    assignment = get_object_or_404(Assignment.objects.select_related('course'), pk=assignment_pk)
    if not assignment.course.students.filter(pk=request.user.pk).exists():
        messages.error(request, 'You must be enrolled in this course to submit.')
        return redirect('courses:dashboard')

    existing = Submission.objects.filter(assignment=assignment, author=request.user).first()
    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES, instance=existing)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.assignment = assignment
            submission.author = request.user
            submission.save()
            messages.success(request, 'Your work has been submitted!')
            return redirect('assessments:submission_detail', pk=submission.pk)
    else:
        form = SubmissionForm(instance=existing)

    return render(
        request,
        'assessments/submission_form.html',
        {'form': form, 'assignment': assignment, 'existing': existing},
    )


@login_required
def submission_detail(request, pk):
    submission = get_object_or_404(
        Submission.objects.select_related('assignment__course', 'author'),
        pk=pk,
    )
    course = submission.assignment.course
    is_instructor = course.instructor == request.user or request.user.is_superuser
    is_author = submission.author == request.user

    if not is_instructor and not is_author:
        messages.error(request, 'You do not have permission to view this submission.')
        return redirect('courses:dashboard')

    completed_reviews = ReviewAssignment.objects.filter(
        submission=submission,
        is_completed=True,
    ).select_related('review', 'reviewer').prefetch_related('review__criterion_scores__criterion')

    return render(
        request,
        'assessments/submission_detail.html',
        {
            'submission': submission,
            'is_instructor': is_instructor,
            'is_author': is_author,
            'completed_reviews': completed_reviews,
            'flag_form': FlagReviewForm(),
        },
    )


@login_required
def allocate_reviews(request, assignment_pk):
    assignment = get_object_or_404(Assignment.objects.select_related('course'), pk=assignment_pk)
    if assignment.course.instructor != request.user and not request.user.is_superuser:
        messages.error(request, 'Only the course instructor can allocate peer reviews.')
        return redirect('courses:assignment_detail', pk=assignment.pk)

    if request.method == 'POST':
        created = MatchingService.allocate_peers(assignment)
        if created > 0:
            messages.success(request, f'Allocated {created} new peer review assignments!')
        else:
            messages.warning(request, 'No new review assignments were created (need at least 2 submissions).')
    return redirect('courses:assignment_detail', pk=assignment.pk)


@login_required
@transaction.atomic
def complete_review(request, ra_pk):
    ra = get_object_or_404(
        ReviewAssignment.objects.select_related('submission__assignment__course', 'submission__author'),
        pk=ra_pk,
    )
    if ra.reviewer != request.user:
        messages.error(request, 'This review is not assigned to you.')
        return redirect('courses:dashboard')

    assignment = ra.submission.assignment
    criteria = list(assignment.criteria.all())
    existing_review = getattr(ra, 'review', None)

    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=existing_review)
        if form.is_valid():
            review = form.save(commit=False)
            review.review_assignment = ra
            review.save()

            for criterion in criteria:
                raw_score = request.POST.get(f'criterion_{criterion.id}', '0')
                comment = request.POST.get(f'comment_{criterion.id}', '').strip()
                try:
                    val = Decimal(raw_score)
                except InvalidOperation:
                    val = Decimal('0')
                val = max(Decimal('0'), min(val, Decimal(criterion.max_score)))
                CriterionScore.objects.update_or_create(
                    review=review,
                    criterion=criterion,
                    defaults={'score': val, 'comment': comment},
                )

            GradingService.calculate_review_total(review)
            ra.is_completed = True
            ra.save(update_fields=['is_completed'])
            GradingService.update_submission_final_score(ra.submission)

            messages.success(request, 'Peer review submitted! Thank you for evaluating your peer.')
            return redirect('courses:assignment_detail', pk=assignment.pk)
    else:
        form = ReviewForm(instance=existing_review)

    return render(
        request,
        'assessments/review_form.html',
        {
            'ra': ra,
            'assignment': assignment,
            'submission': ra.submission,
            'criteria': criteria,
            'form': form,
        },
    )


@login_required
def flag_review(request, review_pk):
    review = get_object_or_404(Review.objects.select_related('review_assignment__submission'), pk=review_pk)
    if review.review_assignment.submission.author != request.user:
        messages.error(request, 'Only the submission author can flag a review.')
        return redirect('courses:dashboard')

    if request.method == 'POST':
        form = FlagReviewForm(request.POST)
        if form.is_valid():
            review.is_flagged = True
            review.flag_reason = form.cleaned_data['flag_reason']
            review.save(update_fields=['is_flagged', 'flag_reason'])
            GradingService.update_submission_final_score(review.review_assignment.submission)
            messages.warning(request, 'Review has been flagged for instructor moderation.')
    return redirect('assessments:submission_detail', pk=review.review_assignment.submission.pk)


@login_required
def mark_helpful(request, review_pk):
    review = get_object_or_404(
        Review.objects.select_related('review_assignment__submission', 'review_assignment__reviewer'),
        pk=review_pk,
    )
    if review.review_assignment.submission.author != request.user:
        messages.error(request, 'Only the submission author can rate feedback.')
        return redirect('courses:dashboard')

    if request.method == 'POST' and review.is_helpful is None:
        review.is_helpful = True
        review.save(update_fields=['is_helpful'])
        reviewer = review.review_assignment.reviewer
        reviewer.reputation_score += 5
        reviewer.save(update_fields=['reputation_score'])
        messages.success(request, 'Marked review as helpful! Reviewer earned +5 reputation.')
    return redirect('assessments:submission_detail', pk=review.review_assignment.submission.pk)


@login_required
def resolve_flag(request, review_pk):
    review = get_object_or_404(
        Review.objects.select_related('review_assignment__submission__assignment__course'),
        pk=review_pk,
    )
    course = review.review_assignment.submission.assignment.course
    if course.instructor != request.user and not request.user.is_superuser:
        messages.error(request, 'Only the course instructor can moderate flagged reviews.')
        return redirect('courses:dashboard')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'dismiss':
            review.is_flagged = False
            review.flag_reason = ''
            review.save(update_fields=['is_flagged', 'flag_reason'])
            GradingService.update_submission_final_score(review.review_assignment.submission)
            messages.success(request, 'Flag dismissed and score recalculated.')
        elif action == 'delete':
            ra = review.review_assignment
            submission = ra.submission
            review.delete()
            ra.is_completed = False
            ra.save(update_fields=['is_completed'])
            GradingService.update_submission_final_score(submission)
            messages.info(request, 'Flagged review removed.')
    return redirect('courses:dashboard')
