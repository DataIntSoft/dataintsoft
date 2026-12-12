from django.urls import path

from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('articles/', views.articles_view, name='articles'),
    path(
        'articles/<int:pk>/status/',
        views.article_status_view,
        name='article_status',
    ),
]
