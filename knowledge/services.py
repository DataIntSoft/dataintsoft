from django.db.models import Q

from .models import Article, Attachment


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
