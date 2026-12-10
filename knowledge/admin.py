from django.contrib import admin

from .models import (
    Article,
    ArticleVersion,
    Category,
    Industry,
    SoftwareProduct,
    Tag,
)


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'sort_order', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('sort_order', 'name')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug', 'sort_order')
    list_filter = ('parent',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('sort_order', 'name')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(SoftwareProduct)
class SoftwareProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'product_type', 'vendor', 'version', 'status')
    list_filter = ('product_type', 'status', 'industries')
    search_fields = ('name', 'vendor', 'short_description')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('industries',)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'industry',
        'author',
        'status',
        'access_level',
        'version_number',
        'views_count',
    )
    list_filter = ('status', 'access_level', 'category', 'industry')
    search_fields = ('title', 'summary', 'content')
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('tags',)


@admin.register(ArticleVersion)
class ArticleVersionAdmin(admin.ModelAdmin):
    list_display = ('article', 'version_number', 'edited_by', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('article__title', 'change_note')
