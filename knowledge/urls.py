from django.urls import path

from . import views

app_name = 'knowledge'

urlpatterns = [
    path('knowledge/', views.article_list_view, name='article_list'),
    path(
        'knowledge/export/xlsx/',
        views.article_list_export_xlsx_view,
        name='articles_export_xlsx',
    ),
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
        'knowledge/<slug:slug>/upload/',
        views.upload_article_attachment_view,
        name='article_upload',
    ),
    path(
        'knowledge/<slug:slug>/versions/<int:version_number>/',
        views.article_version_view,
        name='article_version',
    ),
    path(
        'knowledge/<slug:slug>/export/docx/',
        views.article_export_docx_view,
        name='article_export_docx',
    ),
    path(
        'comments/<int:pk>/delete/',
        views.delete_comment_view,
        name='delete_comment',
    ),
    path('categories/', views.category_list_view, name='category_list'),
    path('industries/', views.industry_list_view, name='industry_list'),
    path('products/', views.product_list_view, name='product_list'),
    path(
        'products/export/xlsx/',
        views.product_list_export_xlsx_view,
        name='products_export_xlsx',
    ),
    path('documents/', views.document_list_view, name='document_list'),
    path(
        'documents/upload/',
        views.upload_document_view,
        name='document_upload',
    ),
    path(
        'documents/<int:pk>/download/',
        views.document_download_view,
        name='document_download',
    ),
    path(
        'documents/<int:pk>/delete/',
        views.delete_document_view,
        name='document_delete',
    ),
    path('glossary/', views.glossary_list_view, name='glossary_list'),
    path('faq/', views.faq_list_view, name='faq_list'),
    path('search/', views.global_search_view, name='global_search'),
]
