from django.contrib import admin
from django.urls import path
from main_app import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth
    path('', views.user_login, name='login'),
    path('login/', views.user_login, name='login'),
    path('register/', views.register_user, name='register'),
    path('logout/', views.user_logout, name='logout'),

    # Main pages
    path('fake_profile_page/', views.fake_profile_page, name='fake_profile_page'),
    path('analytics/', views.analytics, name='analytics'),
]

