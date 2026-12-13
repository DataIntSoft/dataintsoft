import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, Notification
from core.utils import resolve_sort
from users.permissions import can_edit_article, staff_required

from .exporters import (
    export_article_to_docx,
    export_articles_to_xlsx,
    export_products_to_xlsx,
)
from .forms import AttachmentUploadForm, CommentForm
from .models import (
    Article,
    ArticleVersion,
    Attachment,
    Bookmark,
    Category,
    Comment,
    FAQItem,
    GlossaryTerm,
    Industry,
    SoftwareProduct,
    Tag,
)
from .services import (
    filter_articles,
    get_accessible_articles,
    get_accessible_attachments,
    get_available_access_choices,
)


def article_list_view(request):
    """Каталог статей базы знаний с фильтрацией, сортировкой и пагинацией."""
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    tag_slug = request.GET.get('tag', '').strip()
    access_level = request.GET.get('access_level', '').strip()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'newest': ('-created_at', '-id'),
        'updated': ('-updated_at', '-id'),
        'popular': ('-views_count', '-id'),
        'title': ('title', 'id'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'newest')

    articles_qs = get_accessible_articles(request.user)
    articles_qs = filter_articles(
        articles_qs,
        query=query,
        category=category_slug,
        industry=industry_slug,
        tag=tag_slug,
        access_level=access_level,
    ).annotate(
        bookmarks_count=Count('bookmarked_by', distinct=True),
    ).order_by(*order_fields)

    paginator = Paginator(articles_qs, 6)
    page_obj = paginator.get_page(request.GET.get('page'))

    user_bookmark_ids = set()
    if request.user.is_authenticated:
        user_bookmark_ids = set(
            Bookmark.objects.filter(
                user=request.user,
                article_id__in=[a.id for a in page_obj.object_list],
            ).values_list('article_id', flat=True),
        )

    context = {
        'breadcrumbs': build_breadcrumbs(('База знаний', None)),
        'page_obj': page_obj,
        'user_bookmark_ids': user_bookmark_ids,
        'categories': Category.objects.all(),
        'industries': Industry.objects.all(),
        'tags': Tag.objects.all(),
        'access_choices': get_available_access_choices(request.user),
        'selected_query': query,
        'selected_category': category_slug,
        'selected_industry': industry_slug,
        'selected_tag': tag_slug,
        'selected_access': access_level,
        'selected_sort': selected_sort,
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
        if not request.user.is_authenticated:
            messages.warning(
                request,
                'Для доступа к закрытому материалу войдите в систему.',
            )
            return redirect(
                f'{resolve_url(settings.LOGIN_URL)}?next={request.path}',
            )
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
        'bookmarks_count': article.bookmarked_by.count(),
        'comments': comments,
        'comment_form': CommentForm(),
        'attachment_form': AttachmentUploadForm(include_article=False),
        'can_upload_attachment': can_edit_article(request.user, article),
        'related_articles': related_articles,
    }
    return render(request, 'knowledge/article_detail.html', context)


@login_required
@require_POST
def add_comment_view(request, slug):
    """Добавление комментария к статье базы знаний."""
    article = get_object_or_404(Article, slug=slug)
    if not article.is_accessible_by(request.user):
        raise PermissionDenied('Нет прав на комментирование этой статьи.')

    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.article = article
        comment.author = request.user
        comment.save()

        if article.author_id != request.user.id:
            Notification.objects.create(
                recipient=article.author,
                sender=request.user,
                title=f'Новый комментарий к статье «{article.title}»',
                message=(
                    f'{request.user.get_display_name()} оставил(а) '
                    f'комментарий: {comment.text[:120]}'
                ),
                level=Notification.LEVEL_INFO,
                link=f'/knowledge/{article.slug}/',
            )

        AuditLog.record(
            request=request,
            action='Добавлен комментарий',
            object_type='Comment',
            object_repr=article.title,
        )
        messages.success(request, 'Комментарий успешно добавлен.')
    else:
        messages.error(
            request,
            'Комментарий должен содержать не менее 3 символов.',
        )

    return redirect('knowledge:article_detail', slug=article.slug)


@login_required
@require_POST
def delete_comment_view(request, pk):
    """Удаление комментария его автором или администратором."""
    comment = get_object_or_404(
        Comment.objects.select_related('article'),
        pk=pk,
    )
    if not (
        request.user.is_admin_role or comment.author_id == request.user.id
    ):
        raise PermissionDenied('Вы не можете удалить чужой комментарий.')

    article_slug = comment.article.slug
    article_title = comment.article.title
    comment.delete()

    AuditLog.record(
        request=request,
        action='Удалён комментарий',
        object_type='Comment',
        object_repr=article_title,
    )
    messages.info(request, 'Комментарий удалён.')
    return redirect('knowledge:article_detail', slug=article_slug)


def article_version_view(request, slug, version_number):
    """Просмотр сохранённой исторической версии статьи."""
    article = get_object_or_404(Article, slug=slug)
    if not article.is_accessible_by(request.user):
        if not request.user.is_authenticated:
            messages.warning(
                request,
                'Для доступа к закрытому материалу войдите в систему.',
            )
            return redirect(
                f'{resolve_url(settings.LOGIN_URL)}?next={request.path}',
            )
        raise PermissionDenied('Нет прав на просмотр этой версии статьи.')

    version = get_object_or_404(
        ArticleVersion.objects.select_related('edited_by'),
        article=article,
        version_number=version_number,
    )

    breadcrumbs = build_breadcrumbs(
        ('База знаний', '/knowledge/'),
        (article.title, f'/knowledge/{article.slug}/'),
        (f'Версия v{version.version_number}', None),
    )

    context = {
        'breadcrumbs': breadcrumbs,
        'article': article,
        'version': version,
    }
    return render(request, 'knowledge/article_version.html', context)


@login_required
@require_POST
def toggle_bookmark_view(request, slug):
    """Добавление или удаление статьи из избранного пользователя."""
    article = get_object_or_404(Article, slug=slug)
    if not article.is_accessible_by(request.user):
        raise PermissionDenied('Нет прав на добавление статьи в избранное.')

    bookmark, created = Bookmark.objects.get_or_create(
        user=request.user,
        article=article,
    )
    if created:
        is_bookmarked = True
        AuditLog.record(
            request=request,
            action='Добавлено в избранное',
            object_type='Article',
            object_repr=article.title,
        )
        messages.success(request, 'Статья добавлена в избранное.')
    else:
        bookmark.delete()
        is_bookmarked = False
        AuditLog.record(
            request=request,
            action='Удалено из избранного',
            object_type='Article',
            object_repr=article.title,
        )
        messages.info(request, 'Статья удалена из избранного.')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse(
            {
                'is_bookmarked': is_bookmarked,
                'bookmarks_count': article.bookmarked_by.count(),
            },
        )

    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
    ):
        return redirect(next_url)

    return redirect('knowledge:article_detail', slug=article.slug)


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


def industry_list_view(request):
    """Страница отраслевых решений (ретейл, банки, финансы, медицина)."""
    selected_slug = request.GET.get('industry', '').strip()
    accessible = get_accessible_articles(request.user)

    article_counts = dict(
        accessible.values_list('industry_id').annotate(total=Count('id')),
    )

    industries = list(Industry.objects.prefetch_related('products').all())
    selected_industry = None
    for ind in industries:
        ind.articles_count = article_counts.get(ind.id, 0)
        if selected_slug and ind.slug == selected_slug:
            selected_industry = ind

    if selected_industry:
        industry_articles = accessible.filter(industry=selected_industry)
        breadcrumbs = build_breadcrumbs(
            ('Отраслевые решения', '/industries/'),
            (selected_industry.name, None),
        )
        visible_industries = [selected_industry]
    else:
        industry_articles = accessible.filter(industry__isnull=False)[:6]
        breadcrumbs = build_breadcrumbs(('Отраслевые решения', None))
        visible_industries = industries

    context = {
        'breadcrumbs': breadcrumbs,
        'all_industries': industries,
        'industries': visible_industries,
        'selected_industry': selected_industry,
        'industry_articles': industry_articles,
    }
    return render(request, 'knowledge/industry_list.html', context)


def product_list_view(request):
    """Реестр программных продуктов с поиском, фильтрацией и сортировкой."""
    query = request.GET.get('q', '').strip()
    product_type = request.GET.get('type', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    status = request.GET.get('status', '').strip()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'type': ('product_type', 'name'),
        'name': ('name',),
        'vendor': ('vendor', 'name'),
        'updated': ('-updated_at', 'name'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'type')

    products_qs = SoftwareProduct.objects.prefetch_related('industries').all()
    if query:
        products_qs = products_qs.filter(
            Q(name__icontains=query)
            | Q(vendor__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query),
        )
    if product_type:
        products_qs = products_qs.filter(product_type=product_type)
    if industry_slug:
        products_qs = products_qs.filter(industries__slug=industry_slug)
    if status:
        products_qs = products_qs.filter(status=status)

    products_qs = products_qs.distinct().order_by(*order_fields)

    accessible = get_accessible_articles(request.user)
    article_counts = dict(
        accessible.values_list('product_id').annotate(total=Count('id')),
    )

    products = list(products_qs)
    for product in products:
        product.articles_count = article_counts.get(product.id, 0)

    context = {
        'breadcrumbs': build_breadcrumbs(('Программные продукты', None)),
        'products': products,
        'industries': Industry.objects.all(),
        'type_choices': SoftwareProduct.TYPE_CHOICES,
        'status_choices': SoftwareProduct.STATUS_CHOICES,
        'selected_query': query,
        'selected_type': product_type,
        'selected_industry': industry_slug,
        'selected_status': status,
        'selected_sort': selected_sort,
    }
    return render(request, 'knowledge/product_list.html', context)


def document_list_view(request):
    """Публичная библиотека документации и файлов с фильтрацией."""
    query = request.GET.get('q', '').strip()
    ext = request.GET.get('ext', '').strip().lower()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'newest': ('-created_at', '-id'),
        'downloads': ('-downloads_count', '-created_at'),
        'title': ('title', 'id'),
        'size': ('-file_size', 'id'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'newest')

    docs_qs = get_accessible_attachments(request.user)
    if query:
        docs_qs = docs_qs.filter(
            Q(title__icontains=query) | Q(article__title__icontains=query),
        )
    if ext:
        docs_qs = docs_qs.filter(file_ext=ext)
    docs_qs = docs_qs.order_by(*order_fields)

    available_exts = (
        get_accessible_attachments(request.user)
        .exclude(file_ext='')
        .values_list('file_ext', flat=True)
        .distinct()
        .order_by('file_ext')
    )

    context = {
        'breadcrumbs': build_breadcrumbs(('Документация', None)),
        'documents': docs_qs,
        'available_exts': available_exts,
        'selected_query': query,
        'selected_ext': ext,
        'selected_sort': selected_sort,
    }
    return render(request, 'knowledge/document_list.html', context)


def document_download_view(request, pk):
    """Скачивание файла с проверкой доступа и учётом количества загрузок."""
    attachment = get_object_or_404(
        Attachment.objects.select_related('article'),
        pk=pk,
    )

    if attachment.article and not attachment.article.is_accessible_by(
        request.user,
    ):
        raise PermissionDenied('Нет прав на скачивание этого файла.')

    if not attachment.is_public:
        is_owner = (
            request.user.is_authenticated
            and attachment.uploaded_by_id == request.user.id
        )
        is_admin = request.user.is_authenticated and request.user.is_admin_role
        if not (is_owner or is_admin):
            raise PermissionDenied('Файл доступен только владельцу и админу.')

    if not attachment.file or not attachment.file.storage.exists(
        attachment.file.name,
    ):
        messages.error(request, 'Файл не найден в хранилище.')
        return redirect('knowledge:document_list')

    Attachment.objects.filter(pk=attachment.pk).update(
        downloads_count=F('downloads_count') + 1,
    )
    filename = os.path.basename(attachment.file.name)
    return FileResponse(
        attachment.file.open('rb'),
        as_attachment=True,
        filename=filename,
    )


@login_required
def upload_document_view(request):
    """Загрузка документа с компьютера пользователя в библиотеку."""
    articles_qs = get_accessible_articles(request.user)

    if request.method == 'POST':
        form = AttachmentUploadForm(
            request.POST,
            request.FILES,
            articles_qs=articles_qs,
        )
        if form.is_valid():
            attachment = form.save(commit=False)
            attachment.uploaded_by = request.user
            attachment.save()
            AuditLog.record(
                request=request,
                action='Загружен документ',
                object_type='Attachment',
                object_repr=attachment.title,
            )
            messages.success(
                request,
                f'Файл «{attachment.title}» успешно загружен в систему.',
            )
            return redirect('knowledge:document_list')
        messages.error(request, 'Проверьте параметры загружаемого файла.')
    else:
        form = AttachmentUploadForm(articles_qs=articles_qs)

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Документация', '/documents/'),
            ('Загрузка файла', None),
        ),
        'form': form,
    }
    return render(request, 'knowledge/document_upload.html', context)


@login_required
@require_POST
def upload_article_attachment_view(request, slug):
    """Прикрепление файла непосредственно к статье базы знаний."""
    article = get_object_or_404(Article, slug=slug)
    if not can_edit_article(request.user, article):
        raise PermissionDenied('Нет прав на добавление файлов к этой статье.')

    form = AttachmentUploadForm(
        request.POST,
        request.FILES,
        include_article=False,
    )
    if form.is_valid():
        attachment = form.save(commit=False)
        attachment.article = article
        attachment.uploaded_by = request.user
        attachment.save()
        AuditLog.record(
            request=request,
            action='Прикреплён файл к статье',
            object_type='Attachment',
            object_repr=f'{article.title}: {attachment.title}',
        )
        messages.success(
            request,
            f'Файл «{attachment.title}» прикреплён к статье.',
        )
    else:
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, err)

    return redirect('knowledge:article_detail', slug=article.slug)


@login_required
@require_POST
def delete_document_view(request, pk):
    """Удаление загруженного файла его автором или администратором."""
    attachment = get_object_or_404(Attachment, pk=pk)
    is_owner = attachment.uploaded_by_id == request.user.id
    if not (request.user.is_admin_role or is_owner):
        raise PermissionDenied('Вы не можете удалить чужой файл.')

    title = attachment.title
    if attachment.file:
        attachment.file.delete(save=False)
    attachment.delete()

    AuditLog.record(
        request=request,
        action='Удалён документ',
        object_type='Attachment',
        object_repr=title,
    )
    messages.info(request, f'Документ «{title}» удалён.')

    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
    ):
        return redirect(next_url)
    return redirect('knowledge:document_list')


def glossary_list_view(request):
    """Глоссарий терминов управления данными с поиском и алфавитом."""
    query = request.GET.get('q', '').strip()
    letter = request.GET.get('letter', '').strip()
    category_slug = request.GET.get('category', '').strip()

    all_terms = GlossaryTerm.objects.values_list('term', flat=True)
    letters = sorted({item[0].upper() for item in all_terms if item})

    terms_qs = GlossaryTerm.objects.select_related('category').all()
    if query:
        terms_qs = terms_qs.filter(
            Q(term__icontains=query)
            | Q(abbreviation__icontains=query)
            | Q(definition__icontains=query),
        )
    if letter:
        terms_qs = terms_qs.filter(
            Q(term__istartswith=letter)
            | Q(abbreviation__istartswith=letter),
        )
    if category_slug:
        terms_qs = terms_qs.filter(category__slug=category_slug)

    context = {
        'breadcrumbs': build_breadcrumbs(('Глоссарий', None)),
        'terms': terms_qs,
        'letters': letters,
        'categories': Category.objects.all(),
        'selected_query': query,
        'selected_letter': letter.upper() if letter else '',
        'selected_category': category_slug,
    }
    return render(request, 'knowledge/glossary_list.html', context)


def faq_list_view(request):
    """Часто задаваемые вопросы с группировкой по разделам."""
    query = request.GET.get('q', '').strip()
    topic = request.GET.get('topic', '').strip()

    base_qs = FAQItem.objects.filter(is_published=True)
    topics = list(
        base_qs.values_list('topic', flat=True).distinct().order_by('topic'),
    )

    faq_qs = base_qs
    if query:
        faq_qs = faq_qs.filter(
            Q(question__icontains=query) | Q(answer__icontains=query),
        )
    if topic:
        faq_qs = faq_qs.filter(topic=topic)

    grouped_map = {}
    for item in faq_qs:
        grouped_map.setdefault(item.topic, []).append(item)

    grouped_faqs = list(grouped_map.items())

    context = {
        'breadcrumbs': build_breadcrumbs(('Частые вопросы (FAQ)', None)),
        'grouped_faqs': grouped_faqs,
        'topics': topics,
        'selected_query': query,
        'selected_topic': topic,
    }
    return render(request, 'knowledge/faq_list.html', context)


def global_search_view(request):
    """Глобальный поиск по статьям, продуктам, документам, глоссарию и FAQ."""
    query = request.GET.get('q', '').strip()
    scope = request.GET.get('scope', 'all').strip()
    industry_slug = request.GET.get('industry', '').strip()

    valid_scopes = {'all', 'articles', 'products', 'documents', 'glossary', 'faq'}
    if scope not in valid_scopes:
        scope = 'all'

    articles = []
    products = []
    documents = []
    terms = []
    faqs = []

    if query:
        if scope in ('all', 'articles'):
            articles_qs = get_accessible_articles(request.user).filter(
                Q(title__icontains=query)
                | Q(summary__icontains=query)
                | Q(content__icontains=query)
                | Q(tags__name__icontains=query),
            )
            if industry_slug:
                articles_qs = articles_qs.filter(industry__slug=industry_slug)
            articles = list(articles_qs.distinct())

        if scope in ('all', 'products'):
            products_qs = SoftwareProduct.objects.prefetch_related(
                'industries',
            ).filter(
                Q(name__icontains=query)
                | Q(vendor__icontains=query)
                | Q(short_description__icontains=query)
                | Q(description__icontains=query),
            )
            if industry_slug:
                products_qs = products_qs.filter(
                    industries__slug=industry_slug,
                )
            products = list(products_qs.distinct())

        if scope in ('all', 'documents'):
            documents = list(
                get_accessible_attachments(request.user).filter(
                    Q(title__icontains=query)
                    | Q(article__title__icontains=query),
                ),
            )

        if scope in ('all', 'glossary'):
            terms = list(
                GlossaryTerm.objects.select_related('category').filter(
                    Q(term__icontains=query)
                    | Q(abbreviation__icontains=query)
                    | Q(definition__icontains=query),
                ),
            )

        if scope in ('all', 'faq'):
            faqs = list(
                FAQItem.objects.filter(is_published=True).filter(
                    Q(question__icontains=query)
                    | Q(answer__icontains=query),
                ),
            )

    total_results = (
        len(articles)
        + len(products)
        + len(documents)
        + len(terms)
        + len(faqs)
    )
    popular_articles = get_accessible_articles(request.user).order_by(
        '-views_count',
    )[:5]

    context = {
        'breadcrumbs': build_breadcrumbs(('Поиск', None)),
        'query': query,
        'scope': scope,
        'selected_industry': industry_slug,
        'industries': Industry.objects.all(),
        'articles': articles,
        'products': products,
        'documents': documents,
        'terms': terms,
        'faqs': faqs,
        'total_results': total_results,
        'popular_articles': popular_articles,
        'quick_queries': ['PostgreSQL', 'ETL', 'MDM', 'DWH', '152-ФЗ', 'DataHub'],
    }
    return render(request, 'knowledge/search.html', context)


def article_export_docx_view(request, slug):
    """Выгрузка паспорта статьи базы знаний в формате DOCX."""
    article = get_object_or_404(
        Article.objects.select_related(
            'category',
            'industry',
            'product',
            'author',
        ).prefetch_related('tags', 'attachments', 'versions__edited_by'),
        slug=slug,
    )

    if not article.is_accessible_by(request.user):
        if not request.user.is_authenticated:
            messages.warning(
                request,
                'Для выгрузки закрытого материала войдите в систему.',
            )
            return redirect(
                f'{resolve_url(settings.LOGIN_URL)}?next={request.path}',
            )
        raise PermissionDenied('Нет прав на выгрузку этого материала.')

    buffer = export_article_to_docx(article)
    AuditLog.record(
        request=request,
        action='Экспорт статьи в DOCX',
        object_type='Article',
        object_repr=article.title,
    )

    response = HttpResponse(
        buffer.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'wordprocessingml.document'
        ),
    )
    response['Content-Disposition'] = (
        f'attachment; filename="{article.slug}.docx"'
    )
    return response


@staff_required
def article_list_export_xlsx_view(request):
    """Выгрузка реестра доступных статей в формате XLSX."""
    articles_qs = get_accessible_articles(request.user)
    articles_qs = filter_articles(
        articles_qs,
        query=request.GET.get('q', '').strip(),
        category=request.GET.get('category', '').strip(),
        industry=request.GET.get('industry', '').strip(),
        tag=request.GET.get('tag', '').strip(),
        access_level=request.GET.get('access_level', '').strip(),
    ).order_by('-updated_at', '-id')

    buffer = export_articles_to_xlsx(articles_qs)
    AuditLog.record(
        request=request,
        action='Экспорт реестра статей в XLSX',
        object_type='Article',
        object_repr=f'Записей: {articles_qs.count()}',
    )

    response = HttpResponse(
        buffer.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        ),
    )
    response['Content-Disposition'] = (
        'attachment; filename="dataintsoft_articles.xlsx"'
    )
    return response


@login_required
def product_list_export_xlsx_view(request):
    """Выгрузка реестра программных продуктов в формате XLSX."""
    query = request.GET.get('q', '').strip()
    product_type = request.GET.get('type', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    status = request.GET.get('status', '').strip()

    products_qs = SoftwareProduct.objects.prefetch_related('industries').all()
    if query:
        products_qs = products_qs.filter(
            Q(name__icontains=query)
            | Q(vendor__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query),
        )
    if product_type:
        products_qs = products_qs.filter(product_type=product_type)
    if industry_slug:
        products_qs = products_qs.filter(industries__slug=industry_slug)
    if status:
        products_qs = products_qs.filter(status=status)

    products_qs = products_qs.distinct()
    article_counts = dict(
        get_accessible_articles(request.user)
        .values_list('product_id')
        .annotate(total=Count('id')),
    )
    products = list(products_qs)
    for prod in products:
        prod.articles_count = article_counts.get(prod.id, 0)

    buffer = export_products_to_xlsx(products)
    AuditLog.record(
        request=request,
        action='Экспорт реестра продуктов в XLSX',
        object_type='SoftwareProduct',
        object_repr=f'Продуктов: {len(products)}',
    )

    response = HttpResponse(
        buffer.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        ),
    )
    response['Content-Disposition'] = (
        'attachment; filename="dataintsoft_products.xlsx"'
    )
    return response
