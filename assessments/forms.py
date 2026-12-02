from django import forms
from .models import Review, Submission


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ('content', 'reference_url', 'file')
        widgets = {
            'content': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Write your response, methodology, or explanation...'}),
            'reference_url': forms.URLInput(attrs={'placeholder': 'https://github.com/username/repo'}),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ('overall_comment', 'strengths', 'improvements')
        widgets = {
            'overall_comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Summarize your evaluation...'}),
            'strengths': forms.Textarea(attrs={'rows': 2, 'placeholder': 'What did the author do well?'}),
            'improvements': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Constructive suggestions for improvement...'}),
        }


class FlagReviewForm(forms.Form):
    flag_reason = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Explain why this review is unfair or inappropriate...'}),
        required=True,
    )
