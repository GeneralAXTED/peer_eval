from django.contrib import admin
from .models import Assignment, Course, RubricCriterion


class RubricCriterionInline(admin.TabularInline):
    model = RubricCriterion
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'instructor', 'join_code', 'created_at')
    search_fields = ('code', 'title', 'join_code')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'status', 'submission_deadline', 'review_deadline')
    list_filter = ('status', 'is_anonymous', 'course')
    inlines = [RubricCriterionInline]
