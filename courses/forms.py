from django import forms
from .models import Assignment, Course, RubricCriterion


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ('code', 'title', 'description')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class JoinCourseForm(forms.Form):
    join_code = forms.CharField(
        max_length=12,
        label='Course Join Code',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. A1B2C3D4', 'class': 'text-uppercase'}),
    )


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = (
            'title',
            'description',
            'submission_deadline',
            'review_deadline',
            'reviews_per_submission',
            'is_anonymous',
            'status',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'submission_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'review_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class RubricCriterionForm(forms.ModelForm):
    class Meta:
        model = RubricCriterion
        fields = ('title', 'description', 'max_score', 'weight')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
        }
