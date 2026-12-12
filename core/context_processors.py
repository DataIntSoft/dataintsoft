def unread_notifications_count(request):
    """Передаёт в шаблоны количество непрочитанных уведомлений."""
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        count = user.notifications.filter(is_read=False).count()
    else:
        count = 0
    return {'unread_notifications_count': count}
