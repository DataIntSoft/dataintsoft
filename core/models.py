from django.conf import settings
from django.db import models


class FeedbackMessage(models.Model):
    """Обращение из формы обратной связи или запрос на материалы."""

    STATUS_NEW = 'new'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_RESOLVED = 'resolved'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = (
        (STATUS_NEW, 'Новое'),
        (STATUS_IN_PROGRESS, 'В работе'),
        (STATUS_RESOLVED, 'Решено'),
        (STATUS_CLOSED, 'Закрыто'),
    )

    TOPIC_SUPPORT = 'support'
    TOPIC_KNOWLEDGE = 'knowledge'
    TOPIC_PRODUCT = 'product'
    TOPIC_OTHER = 'other'
    TOPIC_CHOICES = (
        (TOPIC_SUPPORT, 'Технический вопрос'),
        (TOPIC_KNOWLEDGE, 'Запрос материала в базу знаний'),
        (TOPIC_PRODUCT, 'Консультация по продукту'),
        (TOPIC_OTHER, 'Другое'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedback_messages',
        verbose_name='Пользователь',
    )
    sender_name = models.CharField('Имя отправителя', max_length=120)
    sender_email = models.EmailField('Электронная почта')
    company = models.CharField('Организация', max_length=150, blank=True)
    topic = models.CharField(
        'Тема обращения',
        max_length=30,
        choices=TOPIC_CHOICES,
        default=TOPIC_SUPPORT,
    )
    subject = models.CharField('Заголовок', max_length=200)
    message = models.TextField('Текст сообщения')
    attachment = models.FileField(
        'Прикреплённый файл',
        upload_to='feedback/%Y/%m/',
        blank=True,
        null=True,
    )
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_NEW,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_feedback',
        verbose_name='Ответственный',
    )
    admin_reply = models.TextField('Ответ специалиста', blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        db_table = 'core_feedback'
        verbose_name = 'Обращение'
        verbose_name_plural = 'Обращения обратной связи'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.subject} ({self.sender_name})'


class Notification(models.Model):
    """Внутреннее уведомление для пользователя."""

    LEVEL_INFO = 'info'
    LEVEL_SUCCESS = 'success'
    LEVEL_WARNING = 'warning'
    LEVEL_CHOICES = (
        (LEVEL_INFO, 'Информация'),
        (LEVEL_SUCCESS, 'Успех'),
        (LEVEL_WARNING, 'Важно'),
    )

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='Получатель',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name='Отправитель',
    )
    title = models.CharField('Заголовок', max_length=200)
    message = models.TextField('Текст уведомления')
    level = models.CharField(
        'Тип',
        max_length=20,
        choices=LEVEL_CHOICES,
        default=LEVEL_INFO,
    )
    link = models.CharField('Ссылка', max_length=255, blank=True)
    is_read = models.BooleanField('Прочитано', default=False)
    created_at = models.DateTimeField('Дата отправки', auto_now_add=True)

    class Meta:
        db_table = 'core_notification'
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.title} -> {self.recipient}'


class AuditLog(models.Model):
    """Журнал аудита действий пользователей."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs',
        verbose_name='Пользователь',
    )
    action = models.CharField('Действие', max_length=120)
    object_type = models.CharField('Тип объекта', max_length=80, blank=True)
    object_repr = models.CharField('Объект', max_length=220, blank=True)
    details = models.TextField('Подробности', blank=True)
    ip_address = models.GenericIPAddressField(
        'IP-адрес',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField('Время события', auto_now_add=True)

    class Meta:
        db_table = 'core_audit_log'
        verbose_name = 'Запись аудита'
        verbose_name_plural = 'Журнал аудита'
        ordering = ('-created_at',)

    def __str__(self):
        actor = self.user.username if self.user else 'Гость'
        return f'[{self.created_at:%Y-%m-%d %H:%M}] {actor}: {self.action}'

    @classmethod
    def record(
        cls,
        request=None,
        user=None,
        action='',
        object_type='',
        object_repr='',
        details='',
    ):
        """Создаёт запись в журнале аудита."""
        actor = user
        ip_addr = None
        if request is not None:
            if actor is None and getattr(request, 'user', None):
                if request.user.is_authenticated:
                    actor = request.user
            forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
            if forwarded:
                ip_addr = forwarded.split(',')[0].strip()
            else:
                ip_addr = request.META.get('REMOTE_ADDR')

        return cls.objects.create(
            user=actor,
            action=action[:120],
            object_type=object_type[:80],
            object_repr=str(object_repr)[:220],
            details=details,
            ip_address=ip_addr,
        )
