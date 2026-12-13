from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from core.models import Notification

from .models import Article, ArticleVersion, Attachment, Bookmark


def get_accessible_articles(user):
    """Возвращает опубликованные статьи, доступные пользователю."""
    queryset = Article.objects.select_related(
        'category',
        'industry',
        'product',
        'author',
    ).prefetch_related('tags').filter(
        status=Article.STATUS_PUBLISHED,
    )

    if user and user.is_authenticated:
        if user.is_client_role:
            return queryset.filter(
                access_level__in=(
                    Article.ACCESS_PUBLIC,
                    Article.ACCESS_CLIENT,
                ),
            )
        return queryset

    return queryset.filter(access_level=Article.ACCESS_PUBLIC)


def filter_articles(
    queryset,
    query='',
    category='',
    industry='',
    tag='',
    access_level='',
):
    """Применяет поисковый запрос и фильтры к выборке статей."""
    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(summary__icontains=query)
            | Q(content__icontains=query),
        )
    if category:
        queryset = queryset.filter(category__slug=category)
    if industry:
        queryset = queryset.filter(industry__slug=industry)
    if tag:
        queryset = queryset.filter(tags__slug=tag)
    if access_level:
        queryset = queryset.filter(access_level=access_level)
    return queryset.distinct()


def get_available_access_choices(user):
    """Возвращает уровни доступа статей, разрешённые пользователю."""
    if not user or not user.is_authenticated:
        return [(Article.ACCESS_PUBLIC, 'Публичный')]
    if user.is_client_role:
        return [
            (Article.ACCESS_PUBLIC, 'Публичный'),
            (Article.ACCESS_CLIENT, 'Для клиентов и сотрудников'),
        ]
    return list(Article.ACCESS_CHOICES)


def get_accessible_attachments(user):
    """Возвращает файлы, доступные пользователю в библиотеке документов."""
    queryset = Attachment.objects.select_related('article', 'uploaded_by')

    if user and user.is_authenticated:
        if user.is_admin_role:
            return queryset
        if user.is_client_role:
            return queryset.filter(
                Q(uploaded_by=user)
                | (
                    Q(is_public=True)
                    & (
                        Q(article__isnull=True)
                        | Q(
                            article__status=Article.STATUS_PUBLISHED,
                            article__access_level__in=(
                                Article.ACCESS_PUBLIC,
                                Article.ACCESS_CLIENT,
                            ),
                        )
                    )
                ),
            ).distinct()
        return queryset.filter(
            Q(uploaded_by=user)
            | (
                Q(is_public=True)
                & (
                    Q(article__isnull=True)
                    | Q(article__status=Article.STATUS_PUBLISHED)
                )
            ),
        ).distinct()

    return queryset.filter(
        is_public=True,
    ).filter(
        Q(article__isnull=True)
        | Q(
            article__status=Article.STATUS_PUBLISHED,
            article__access_level=Article.ACCESS_PUBLIC,
        ),
    ).distinct()


CYRILLIC_MAP = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e',
    'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k',
    'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
    'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
    'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '',
    'э': 'e', 'ю': 'yu', 'я': 'ya',
}


def transliterate_text(value):
    """Преобразует кириллицу в латиницу для формирования URL-кода."""
    chars = []
    for ch in value.lower():
        chars.append(CYRILLIC_MAP.get(ch, ch))
    return ''.join(chars)


def generate_unique_slug(title, model_cls, instance_pk=None):
    """Генерирует уникальный slug на основе заголовка."""
    base = slugify(transliterate_text(title)) or 'item'
    base = base[:200]
    candidate = base
    counter = 1
    qs = model_cls.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=candidate).exists():
        candidate = f'{base}-{counter}'
        counter += 1
    return candidate


def save_article_with_version(
    article,
    editor,
    change_note='',
    is_new=False,
):
    """Сохраняет статью, создаёт запись версии и отправляет уведомления."""
    if article.status == Article.STATUS_PUBLISHED and not article.published_at:
        article.published_at = timezone.now()

    if is_new:
        article.version_number = 1
        article.save()
        ArticleVersion.objects.create(
            article=article,
            version_number=1,
            title=article.title,
            content=article.content,
            change_note=change_note or 'Первоначальная публикация материала',
            edited_by=editor,
        )
        return article

    article.version_number = (article.version_number or 1) + 1
    article.save()
    ArticleVersion.objects.create(
        article=article,
        version_number=article.version_number,
        title=article.title,
        content=article.content,
        change_note=change_note or 'Обновление содержания статьи',
        edited_by=editor,
    )

    recipient_ids = set(
        Bookmark.objects.filter(article=article).values_list(
            'user_id',
            flat=True,
        ),
    )
    if article.author_id:
        recipient_ids.add(article.author_id)
    recipient_ids.discard(editor.id)

    for recipient_id in recipient_ids:
        Notification.objects.create(
            recipient_id=recipient_id,
            sender=editor,
            title=(
                f'Обновлена статья «{article.title}» '
                f'(v{article.version_number})'
            ),
            message=(
                f'Редактор {editor.get_display_name()} обновил(а) материал. '
                f'Комментарий: {change_note or "актуализация текста"}.'
            ),
            level=Notification.LEVEL_INFO,
            link=f'/knowledge/{article.slug}/',
        )

    return article
