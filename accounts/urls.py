from django.urls import path
from . import views

urlpatterns = [
    path('', views.auth_page, name='auth'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('settings/', views.account_settings, name='account_settings'),
    path('logout/', views.logout_view, name='logout'),
]
