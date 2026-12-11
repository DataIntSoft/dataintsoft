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
    path(
        'knowledge/<slug:slug>/comment/',
        views.add_comment_view,
        name='add_comment',
    ),
    path(
        'knowledge/<slug:slug>/bookmark/',
        views.toggle_bookmark_view,
        name='toggle_bookmark',
    ),
    path(
        'comments/<int:pk>/delete/',
        views.delete_comment_view,
        name='delete_comment',
    ),
    path('categories/', views.category_list_view, name='category_list'),
    path('industries/', views.industry_list_view, name='industry_list'),
    path('products/', views.product_list_view, name='product_list'),
    path('documents/', views.document_list_view, name='document_list'),
    path(
        'documents/<int:pk>/download/',
        views.document_download_view,
        name='document_download',
    ),
    path('glossary/', views.glossary_list_view, name='glossary_list'),
    path('faq/', views.faq_list_view, name='faq_list'),
    path('search/', views.global_search_view, name='global_search'),
]
