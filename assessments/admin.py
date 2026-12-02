from django.contrib import admin
from .models import CriterionScore, Review, ReviewAssignment, Submission


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'assignment', 'author', 'final_score', 'submitted_at')
    list_filter = ('assignment',)


@admin.register(ReviewAssignment)
class ReviewAssignmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'submission', 'reviewer', 'is_completed', 'assigned_at')
    list_filter = ('is_completed',)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'review_assignment', 'total_score', 'is_flagged', 'is_helpful', 'submitted_at')
    list_filter = ('is_flagged', 'is_helpful')


@admin.register(CriterionScore)
class CriterionScoreAdmin(admin.ModelAdmin):
    list_display = ('review', 'criterion', 'score')
