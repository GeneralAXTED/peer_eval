import random
from decimal import Decimal
from django.db import transaction
from courses.models import Assignment
from .models import ReviewAssignment, Submission


class MatchingService:
    """Allocates peer reviewers to submissions while avoiding self-reviews."""

    @staticmethod
    @transaction.atomic
    def allocate_peers(assignment: Assignment) -> int:
        """
        Assign `assignment.reviews_per_submission` reviewers to each submission.
        Uses a shuffled circular offset so no student reviews their own work.
        Returns the number of new ReviewAssignment records created.
        """
        submissions = list(
            Submission.objects.filter(assignment=assignment).select_related('author')
        )
        n = len(submissions)
        if n < 2:
            return 0

        random.shuffle(submissions)
        k = min(assignment.reviews_per_submission, n - 1)
        created_count = 0

        for i, submission in enumerate(submissions):
            for offset in range(1, k + 1):
                reviewer = submissions[(i + offset) % n].author
                if reviewer == submission.author:
                    continue
                _, created = ReviewAssignment.objects.get_or_create(
                    submission=submission,
                    reviewer=reviewer,
                )
                if created:
                    created_count += 1

        if assignment.status == Assignment.Status.OPEN:
            assignment.status = Assignment.Status.IN_REVIEW
            assignment.save(update_fields=['status'])

        return created_count


class GradingService:
    """Computes weighted rubric scores and updates submission final scores."""

    @staticmethod
    def calculate_review_total(review) -> Decimal:
        """Sum weighted criterion scores for a single review."""
        total = Decimal('0.00')
        for cs in review.criterion_scores.select_related('criterion'):
            total += cs.score * cs.criterion.weight
        review.total_score = total
        review.save(update_fields=['total_score'])
        return total

    @staticmethod
    def update_submission_final_score(submission: Submission) -> Decimal | None:
        """Average total_score across all completed, non-flagged reviews."""
        completed_reviews = [
            ra.review
            for ra in submission.assigned_reviews.filter(is_completed=True).select_related('review')
            if hasattr(ra, 'review') and not ra.review.is_flagged
        ]
        if not completed_reviews:
            submission.final_score = None
            submission.save(update_fields=['final_score'])
            return None

        avg = sum(r.total_score for r in completed_reviews) / Decimal(len(completed_reviews))
        submission.final_score = round(avg, 2)
        submission.save(update_fields=['final_score'])
        return submission.final_score
