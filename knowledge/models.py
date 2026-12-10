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
    version = models.CharField('Актуальная версия', max_length=40, default='1.0')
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
