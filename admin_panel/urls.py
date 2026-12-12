from django.urls import path

from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('articles/', views.articles_view, name='articles'),
    path(
        'articles/bulk/',
        views.articles_bulk_view,
        name='articles_bulk',
    ),
    path(
        'articles/<int:pk>/status/',
        views.article_status_view,
        name='article_status',
    ),
    path('users/', views.users_view, name='users'),
    path('users/bulk/', views.users_bulk_view, name='users_bulk'),
    path('users/<int:pk>/role/', views.user_role_view, name='user_role'),
]
