from django.urls import path

from . import views

app_name = 'knowledge'

urlpatterns = [
    path('knowledge/', views.article_list_view, name='article_list'),
    path(
        'knowledge/<slug:slug>/',
        views.article_detail_view,
        name='article_detail',
    ),
]
