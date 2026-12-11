from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F
from django.shortcuts import get_object_or_404, render

from core.breadcrumbs import build_breadcrumbs

from .models import Article, Category, GlossaryTerm, Industry, Tag
from .services import filter_articles, get_accessible_articles


def article_list_view(request):
    """Каталог статей базы знаний с фильтрацией и пагинацией."""
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    tag_slug = request.GET.get('tag', '').strip()

    articles_qs = get_accessible_articles(request.user)
    articles_qs = filter_articles(
        articles_qs,
        query=query,
        category=category_slug,
        industry=industry_slug,
        tag=tag_slug,
    )

    paginator = Paginator(articles_qs, 6)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'breadcrumbs': build_breadcrumbs(('База знаний', None)),
        'page_obj': page_obj,
        'categories': Category.objects.all(),
        'industries': Industry.objects.all(),
        'tags': Tag.objects.all(),
        'selected_query': query,
        'selected_category': category_slug,
        'selected_industry': industry_slug,
        'selected_tag': tag_slug,
    }
    return render(request, 'knowledge/article_list.html', context)


def article_detail_view(request, slug):
    """Детальная страница статьи базы знаний."""
    article = get_object_or_404(
        Article.objects.select_related(
            'category',
            'industry',
            'product',
            'author',
        ).prefetch_related(
            'tags',
            'attachments',
            'versions__edited_by',
        ),
        slug=slug,
    )

    if not article.is_accessible_by(request.user):
        raise PermissionDenied('У вас нет прав для просмотра этой статьи.')

    Article.objects.filter(pk=article.pk).update(
        views_count=F('views_count') + 1,
    )
    article.views_count += 1

    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = article.bookmarked_by.filter(
            user=request.user,
        ).exists()

    comments = article.comments.select_related('author').filter(
        is_approved=True,
    )
    related_articles = get_accessible_articles(request.user).filter(
        category=article.category,
    ).exclude(pk=article.pk)[:3]

    breadcrumbs = build_breadcrumbs(
        ('База знаний', '/knowledge/'),
        (article.category.name, f'/knowledge/?category={article.category.slug}'),
        (article.title, None),
    )

    context = {
        'breadcrumbs': breadcrumbs,
        'article': article,
        'is_bookmarked': is_bookmarked,
        'comments': comments,
        'related_articles': related_articles,
    }
    return render(request, 'knowledge/article_detail.html', context)


def category_list_view(request):
    """Страница категорий и тематических направлений базы знаний."""
    accessible = get_accessible_articles(request.user)
    article_counts = dict(
        accessible.values_list('category_id').annotate(total=Count('id')),
    )
    term_counts = dict(
        GlossaryTerm.objects.values_list('category_id').annotate(
            total=Count('id'),
        ),
    )

    categories = list(Category.objects.select_related('parent').all())
    for cat in categories:
        cat.articles_count = article_counts.get(cat.id, 0)
        cat.terms_count = term_counts.get(cat.id, 0)

    context = {
        'breadcrumbs': build_breadcrumbs(('Категории', None)),
        'categories': categories,
    }
    return render(request, 'knowledge/category_list.html', context)
