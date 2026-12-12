from django.urls import path

from . import views

app_name = 'users'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('cabinet/', views.cabinet_overview_view, name='cabinet'),
    path(
        'cabinet/materials/',
        views.cabinet_materials_view,
        name='cabinet_materials',
    ),
    path(
        'cabinet/article/create/',
        views.cabinet_article_create_view,
        name='cabinet_article_create',
    ),
    path(
        'cabinet/article/<int:pk>/edit/',
        views.cabinet_article_edit_view,
        name='cabinet_article_edit',
    ),
    path(
        'cabinet/bookmarks/',
        views.cabinet_bookmarks_view,
        name='cabinet_bookmarks',
    ),
    path(
        'cabinet/notifications/',
        views.cabinet_notifications_view,
        name='cabinet_notifications',
    ),
    path('cabinet/files/', views.cabinet_files_view, name='cabinet_files'),
    path(
        'cabinet/activity/',
        views.cabinet_activity_view,
        name='cabinet_activity',
    ),
]
