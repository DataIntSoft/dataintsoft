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
