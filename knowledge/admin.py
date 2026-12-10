from django.contrib import admin

from .models import (
    Article,
    ArticleVersion,
    Attachment,
    Bookmark,
    Category,
    Comment,
    FAQItem,
    GlossaryTerm,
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


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'article',
        'uploaded_by',
        'file_ext',
        'file_size',
        'is_public',
        'downloads_count',
    )
    list_filter = ('is_public', 'file_ext', 'created_at')
    search_fields = ('title', 'article__title')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('article', 'author', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('text', 'article__title', 'author__username')


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ('user', 'article', 'created_at')
    search_fields = ('user__username', 'article__title')


@admin.register(GlossaryTerm)
class GlossaryTermAdmin(admin.ModelAdmin):
    list_display = ('term', 'abbreviation', 'category', 'created_at')
    list_filter = ('category',)
    search_fields = ('term', 'abbreviation', 'definition')
    prepopulated_fields = {'slug': ('term',)}


@admin.register(FAQItem)
class FAQItemAdmin(admin.ModelAdmin):
    list_display = ('question', 'topic', 'sort_order', 'is_published')
    list_filter = ('topic', 'is_published')
    search_fields = ('question', 'answer')
