from django.db.models import Q

from .models import Article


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


def filter_articles(queryset, query='', category='', industry='', tag=''):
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
    return queryset.distinct()
