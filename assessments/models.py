from django.conf import settings
from django.db import models
from courses.models import Assignment, RubricCriterion


class Submission(models.Model):
    """A student's work submitted for peer evaluation."""

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    content = models.TextField(help_text='Written answer, explanation, or notes.')
    reference_url = models.URLField(blank=True, help_text='Optional GitHub repo, doc, or demo URL.')
    file = models.FileField(upload_to='submissions/', blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    final_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ('assignment', 'author')
        ordering = ['-submitted_at']

    def __str__(self) -> str:
        return f"{self.author.username} -> {self.assignment.title}"


class ReviewAssignment(models.Model):
    """Maps a student reviewer to a peer's submission."""

    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name='assigned_reviews',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews_to_complete',
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('submission', 'reviewer')
        ordering = ['is_completed', '-assigned_at']

    def __str__(self) -> str:
        status = 'Done' if self.is_completed else 'Pending'
        return f"{self.reviewer.username} reviewing {self.submission.id} ({status})"


class Review(models.Model):
    """A completed peer evaluation for a ReviewAssignment."""

    review_assignment = models.OneToOneField(
        ReviewAssignment,
        on_delete=models.CASCADE,
        related_name='review',
    )
    overall_comment = models.TextField()
    strengths = models.TextField(blank=True)
    improvements = models.TextField(blank=True)
    total_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_flagged = models.BooleanField(default=False)
    flag_reason = models.TextField(blank=True)
    is_helpful = models.BooleanField(null=True, blank=True)

    def __str__(self) -> str:
        return f"Review #{self.id} (Score: {self.total_score})"


class CriterionScore(models.Model):
    """Score and optional comment for a single rubric criterion within a Review."""

    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='criterion_scores',
    )
    criterion = models.ForeignKey(
        RubricCriterion,
        on_delete=models.CASCADE,
        related_name='scores',
    )
    score = models.DecimalField(max_digits=5, decimal_places=2)
    comment = models.TextField(blank=True)

    class Meta:
        unique_together = ('review', 'criterion')

    def __str__(self) -> str:
        return f"{self.criterion.title}: {self.score}"
