from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('courses/create/', views.course_create, name='course_create'),
    path('courses/join/', views.course_join, name='course_join'),
    path('courses/<int:pk>/', views.course_detail, name='course_detail'),
    path('courses/<int:course_pk>/assignments/create/', views.assignment_create, name='assignment_create'),
    path('assignments/<int:pk>/', views.assignment_detail, name='assignment_detail'),
    path('assignments/<int:assignment_pk>/criteria/add/', views.criterion_add, name='criterion_add'),
]
