import os

from django.conf import settings
from django.db import models


class Industry(models.Model):
    """Отрасль экономики для классификации знаний и решений."""

    name = models.CharField('Название отрасли', max_length=120, unique=True)
    slug = models.SlugField('URL-код', max_length=120, unique=True)
    description = models.TextField('Описание отрасли', blank=True)
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_industry'
        verbose_name = 'Отрасль'
        verbose_name_plural = 'Отрасли'
        ordering = ('sort_order', 'name')

    def __str__(self):
        return self.name


class Category(models.Model):
    """Тематическая категория материалов базы знаний."""

    name = models.CharField('Название категории', max_length=120, unique=True)
    slug = models.SlugField('URL-код', max_length=120, unique=True)
    description = models.TextField('Описание', blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='Родительская категория',
    )
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_category'
        verbose_name = 'Категория знаний'
        verbose_name_plural = 'Категории знаний'
        ordering = ('sort_order', 'name')

    def __str__(self):
        if self.parent:
            return f'{self.parent.name} / {self.name}'
        return self.name


class Tag(models.Model):
    """Тег для быстрого поиска материалов."""

    name = models.CharField('Название тега', max_length=60, unique=True)
    slug = models.SlugField('URL-код', max_length=60, unique=True)

    class Meta:
        db_table = 'knowledge_tag'
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ('name',)

    def __str__(self):
        return self.name


class SoftwareProduct(models.Model):
    """Программный продукт собственной разработки или партнёрское решение."""

    TYPE_OWN = 'own'
    TYPE_PARTNER = 'partner'
    TYPE_CHOICES = (
        (TYPE_OWN, 'Собственная разработка'),
        (TYPE_PARTNER, 'ПО партнёров'),
    )

    STATUS_ACTIVE = 'active'
    STATUS_PILOT = 'pilot'
    STATUS_LEGACY = 'legacy'
    STATUS_CHOICES = (
        (STATUS_ACTIVE, 'В промышленной эксплуатации'),
        (STATUS_PILOT, 'Пилотный проект'),
        (STATUS_LEGACY, 'Архивная версия'),
    )

    name = models.CharField('Название продукта', max_length=150, unique=True)
    slug = models.SlugField('URL-код', max_length=150, unique=True)
    product_type = models.CharField(
        'Происхождение',
        max_length=20,
        choices=TYPE_CHOICES,
        default=TYPE_OWN,
    )
    vendor = models.CharField(
        'Разработчик / вендор',
        max_length=150,
        default='ООО «Дата Интегрейшн Софтвер»',
    )
    version = models.CharField(
        'Актуальная версия',
        max_length=40,
        default='1.0',
    )
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
    )
    industries = models.ManyToManyField(
        Industry,
        related_name='products',
        blank=True,
        verbose_name='Отрасли применения',
    )
    short_description = models.CharField('Краткое описание', max_length=300)
    description = models.TextField('Подробное описание')
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        db_table = 'knowledge_product'
        verbose_name = 'Программный продукт'
        verbose_name_plural = 'Программные продукты'
        ordering = ('product_type', 'name')

    def __str__(self):
        return f'{self.name} (v{self.version})'


class Article(models.Model):
    """Статья базы знаний."""

    STATUS_DRAFT = 'draft'
    STATUS_REVIEW = 'review'
    STATUS_PUBLISHED = 'published'
    STATUS_ARCHIVED = 'archived'
    STATUS_CHOICES = (
        (STATUS_DRAFT, 'Черновик'),
        (STATUS_REVIEW, 'На проверке'),
        (STATUS_PUBLISHED, 'Опубликовано'),
        (STATUS_ARCHIVED, 'В архиве'),
    )

    ACCESS_PUBLIC = 'public'
    ACCESS_CLIENT = 'client'
    ACCESS_INTERNAL = 'internal'
    ACCESS_CHOICES = (
        (ACCESS_PUBLIC, 'Публичный'),
        (ACCESS_CLIENT, 'Для клиентов и сотрудников'),
        (ACCESS_INTERNAL, 'Внутренний'),
    )

    title = models.CharField('Заголовок', max_length=220)
    slug = models.SlugField('URL-код', max_length=220, unique=True)
    summary = models.CharField('Краткое описание', max_length=350)
    content = models.TextField('Текст статьи')
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='articles',
        verbose_name='Категория',
    )
    industry = models.ForeignKey(
        Industry,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles',
        verbose_name='Отрасль',
    )
    product = models.ForeignKey(
        SoftwareProduct,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles',
        verbose_name='Программный продукт',
    )
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='articles',
        verbose_name='Теги',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='articles',
        verbose_name='Автор',
    )
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
    )
    access_level = models.CharField(
        'Уровень доступа',
        max_length=20,
        choices=ACCESS_CHOICES,
        default=ACCESS_PUBLIC,
    )
    version_number = models.PositiveIntegerField('Версия', default=1)
    views_count = models.PositiveIntegerField('Просмотры', default=0)
    is_featured = models.BooleanField('Закреплена на главной', default=False)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    published_at = models.DateTimeField(
        'Дата публикации',
        null=True,
        blank=True,
    )

    class Meta:
        db_table = 'knowledge_article'
        verbose_name = 'Статья'
        verbose_name_plural = 'Статьи'
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    def is_accessible_by(self, user):
        """Проверяет доступность статьи для пользователя."""
        if user and user.is_authenticated:
            if user.is_admin_role or self.author_id == user.id:
                return True
            if self.status != self.STATUS_PUBLISHED:
                return False
            if user.is_client_role:
                return self.access_level in (
                    self.ACCESS_PUBLIC,
                    self.ACCESS_CLIENT,
                )
            return True

        return (
            self.status == self.STATUS_PUBLISHED
            and self.access_level == self.ACCESS_PUBLIC
        )


class ArticleVersion(models.Model):
    """История версий статьи."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='versions',
        verbose_name='Статья',
    )
    version_number = models.PositiveIntegerField('Номер версии')
    title = models.CharField('Заголовок', max_length=220)
    content = models.TextField('Содержание')
    change_note = models.CharField(
        'Комментарий к изменению',
        max_length=255,
        blank=True,
    )
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='article_versions',
        verbose_name='Редактор',
    )
    created_at = models.DateTimeField('Дата изменения', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_article_version'
        verbose_name = 'Версия статьи'
        verbose_name_plural = 'Версии статей'
        unique_together = ('article', 'version_number')
        ordering = ('-version_number', '-created_at')

    def __str__(self):
        return f'{self.article.title} (v{self.version_number})'


class Attachment(models.Model):
    """Загруженный пользователем файл или документ базы знаний."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='attachments',
        verbose_name='Статья',
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_files',
        verbose_name='Загрузил',
    )
    title = models.CharField('Название документа', max_length=200)
    file = models.FileField('Файл', upload_to='documents/%Y/%m/')
    file_size = models.PositiveIntegerField('Размер (байт)', default=0)
    file_ext = models.CharField('Расширение', max_length=20, blank=True)
    is_public = models.BooleanField(
        'Доступен всем пользователям',
        default=True,
    )
    downloads_count = models.PositiveIntegerField('Скачиваний', default=0)
    created_at = models.DateTimeField('Дата загрузки', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_attachment'
        verbose_name = 'Вложение'
        verbose_name_plural = 'Вложения'
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.file:
            if not self.file_ext:
                _, ext = os.path.splitext(self.file.name)
                self.file_ext = ext.lower().lstrip('.')
            if not self.file_size:
                try:
                    self.file_size = self.file.size
                except (OSError, ValueError):
                    pass
        super().save(*args, **kwargs)

    def get_readable_size(self):
        """Возвращает размер файла в удобном для чтения виде."""
        size = self.file_size or 0
        if size < 1024:
            return f'{size} Б'
        if size < 1024 * 1024:
            return f'{size / 1024:.1f} КБ'
        return f'{size / (1024 * 1024):.1f} МБ'


class Comment(models.Model):
    """Комментарий пользователя к статье базы знаний."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Статья',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Автор',
    )
    text = models.TextField('Текст комментария')
    is_approved = models.BooleanField('Одобрен', default=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_comment'
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ('created_at',)

    def __str__(self):
        return f'Комментарий от {self.author} к «{self.article}»'


class Bookmark(models.Model):
    """Закладка (избранная статья пользователя)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookmarks',
        verbose_name='Пользователь',
    )
    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name='bookmarked_by',
        verbose_name='Статья',
    )
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_bookmark'
        verbose_name = 'Избранный материал'
        verbose_name_plural = 'Избранные материалы'
        unique_together = ('user', 'article')
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.user} -> {self.article}'


class GlossaryTerm(models.Model):
    """Термин предметной области управления данными и СУБД."""

    term = models.CharField('Термин', max_length=150, unique=True)
    slug = models.SlugField('URL-код', max_length=150, unique=True)
    abbreviation = models.CharField(
        'Аббревиатура',
        max_length=40,
        blank=True,
    )
    definition = models.TextField('Определение')
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='glossary_terms',
        verbose_name='Категория',
    )
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_glossary_term'
        verbose_name = 'Термин глоссария'
        verbose_name_plural = 'Глоссарий терминов'
        ordering = ('term',)

    def __str__(self):
        if self.abbreviation:
            return f'{self.term} ({self.abbreviation})'
        return self.term


class FAQItem(models.Model):
    """Часто задаваемый вопрос по платформе и продуктам."""

    question = models.CharField('Вопрос', max_length=255)
    answer = models.TextField('Ответ')
    topic = models.CharField(
        'Раздел',
        max_length=100,
        default='Общие вопросы',
    )
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)
    is_published = models.BooleanField('Опубликован', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        db_table = 'knowledge_faq'
        verbose_name = 'Вопрос FAQ'
        verbose_name_plural = 'Вопросы и ответы (FAQ)'
        ordering = ('sort_order', 'id')

    def __str__(self):
        return self.question
