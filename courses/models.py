import secrets
import string
from django.conf import settings
from django.db import models


def generate_join_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(8))


class Course(models.Model):
    """A course created by an instructor where students enroll and evaluate each other."""

    title = models.CharField(max_length=200)
    code = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='taught_courses',
    )
    join_code = models.CharField(
        max_length=12,
        unique=True,
        default=generate_join_code,
    )
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='enrolled_courses',
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.code} - {self.title}"


class Assignment(models.Model):
    """A peer-evaluated assignment within a course."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        OPEN = 'open', 'Open for Submissions'
        IN_REVIEW = 'in_review', 'In Peer Review'
        CLOSED = 'closed', 'Closed & Finalized'

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='assignments',
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    submission_deadline = models.DateTimeField()
    review_deadline = models.DateTimeField()
    reviews_per_submission = models.PositiveIntegerField(default=2)
    is_anonymous = models.BooleanField(
        default=True,
        help_text='Hide student identities during peer review (double-blind).',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def max_possible_score(self) -> float:
        return float(
            sum(c.max_score * float(c.weight) for c in self.criteria.all())
        )

    def __str__(self) -> str:
        return f"{self.course.code}: {self.title}"


class RubricCriterion(models.Model):
    """A grading criterion on an assignment's rubric."""

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='criteria',
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    max_score = models.PositiveIntegerField(default=10)
    weight = models.DecimalField(max_digits=4, decimal_places=2, default=1.00)

    class Meta:
        ordering = ['id']

    def __str__(self) -> str:
        return f"{self.title} (Max: {self.max_score}, Weight: {self.weight})"
