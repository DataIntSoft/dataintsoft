from django.contrib import admin

from .models import AuditLog, FeedbackMessage, Notification


@admin.register(FeedbackMessage)
class FeedbackMessageAdmin(admin.ModelAdmin):
    list_display = (
        'subject',
        'sender_name',
        'sender_email',
        'topic',
        'status',
        'assigned_to',
        'created_at',
    )
    list_filter = ('status', 'topic', 'created_at')
    search_fields = ('subject', 'sender_name', 'sender_email', 'message')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'level', 'is_read', 'created_at')
    list_filter = ('level', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__username')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        'action',
        'user',
        'object_type',
        'object_repr',
        'ip_address',
        'created_at',
    )
    list_filter = ('action', 'object_type', 'created_at')
    search_fields = ('action', 'object_repr', 'details', 'user__username')
