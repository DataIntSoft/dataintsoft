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
    path(
        'users/export/xlsx/',
        views.users_export_xlsx_view,
        name='users_export_xlsx',
    ),
    path('users/<int:pk>/role/', views.user_role_view, name='user_role'),
    path('taxonomy/', views.taxonomy_view, name='taxonomy'),
    path(
        'taxonomy/<str:entity>/save/',
        views.taxonomy_save_view,
        name='taxonomy_save',
    ),
    path(
        'taxonomy/<str:entity>/<int:pk>/delete/',
        views.taxonomy_delete_view,
        name='taxonomy_delete',
    ),
    path('feedback/', views.feedback_view, name='feedback'),
    path('feedback/bulk/', views.feedback_bulk_view, name='feedback_bulk'),
    path(
        'feedback/<int:pk>/update/',
        views.feedback_update_view,
        name='feedback_update',
    ),
    path('audit/', views.audit_view, name='audit'),
    path('audit/files/bulk/', views.files_bulk_view, name='files_bulk'),
]
