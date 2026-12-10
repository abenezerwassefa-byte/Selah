from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('generate/', views.generate_presentation, name='generate_presentation'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('previous-presentations/', views.previous_presentations, name='previous_presentations'),
    path('presentations/<int:presentation_id>/edit/', views.edit_presentation, name='edit_presentation'),
    path('presentations/<int:presentation_id>/delete/', views.delete_presentation, name='delete_presentation'),
    path('presentations/<int:presentation_id>/', views.presentation_view, name='presentation_view'),
    path('viewer/', views.viewer, name='viewer'),

]
