from django.urls import path
from . import views

app_name = 'assessments'

urlpatterns = [
    path('assignments/<int:assignment_pk>/submit/', views.submit_work, name='submit_work'),
    path('submissions/<int:pk>/', views.submission_detail, name='submission_detail'),
    path('assignments/<int:assignment_pk>/allocate/', views.allocate_reviews, name='allocate_reviews'),
    path('review-assignments/<int:ra_pk>/review/', views.complete_review, name='complete_review'),
    path('reviews/<int:review_pk>/flag/', views.flag_review, name='flag_review'),
    path('reviews/<int:review_pk>/helpful/', views.mark_helpful, name='mark_helpful'),
    path('reviews/<int:review_pk>/resolve/', views.resolve_flag, name='resolve_flag'),
]
