from django.core.paginator import Paginator
from django.shortcuts import render

from core.breadcrumbs import build_breadcrumbs

from .models import Category, Industry, Tag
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
