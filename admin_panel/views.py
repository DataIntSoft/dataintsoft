from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, FeedbackMessage, Notification
from knowledge.models import (
    Article,
    Attachment,
    Category,
    Industry,
    SoftwareProduct,
)
from knowledge.services import filter_articles
from users.models import User
from users.permissions import admin_required


@admin_required
def dashboard_view(request):
    """Главная страница панели администратора со сводной статистикой."""
    role_counts = dict(
        User.objects.values_list('role').annotate(total=Count('id')),
    )
    role_stats = [
        {
            'label': label,
            'code': code,
            'count': role_counts.get(code, 0),
        }
        for code, label in User.ROLE_CHOICES
    ]

    industry_stats = Industry.objects.annotate(
        articles_count=Count('articles', distinct=True),
        products_count=Count('products', distinct=True),
    ).order_by('sort_order', 'name')

    context = {
        'breadcrumbs': build_breadcrumbs(('Панель администратора', None)),
        'articles_total': Article.objects.count(),
        'articles_published': Article.objects.filter(
            status=Article.STATUS_PUBLISHED,
        ).count(),
        'articles_review': Article.objects.filter(
            status=Article.STATUS_REVIEW,
        ).count(),
        'articles_draft': Article.objects.filter(
            status=Article.STATUS_DRAFT,
        ).count(),
        'users_total': User.objects.count(),
        'feedback_total': FeedbackMessage.objects.count(),
        'feedback_new': FeedbackMessage.objects.filter(
            status=FeedbackMessage.STATUS_NEW,
        ).count(),
        'files_total': Attachment.objects.count(),
        'products_total': SoftwareProduct.objects.count(),
        'role_stats': role_stats,
        'industry_stats': industry_stats,
        'recent_feedback': FeedbackMessage.objects.all()[:5],
        'recent_logs': AuditLog.objects.select_related('user').all()[:8],
    }
    return render(request, 'admin_panel/dashboard.html', context)


@admin_required
def articles_view(request):
    """Управление статьями и модерация публикаций."""
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    category_slug = request.GET.get('category', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    access_level = request.GET.get('access_level', '').strip()
    author_id = request.GET.get('author', '').strip()

    articles_qs = Article.objects.select_related(
        'category',
        'industry',
        'author',
    ).all()
    articles_qs = filter_articles(
        articles_qs,
        query=query,
        category=category_slug,
        industry=industry_slug,
        access_level=access_level,
    )
    if status:
        articles_qs = articles_qs.filter(status=status)
    if author_id.isdigit():
        articles_qs = articles_qs.filter(author_id=int(author_id))

    authors = User.objects.filter(
        role__in=(User.ROLE_ADMIN, User.ROLE_EXPERT, User.ROLE_EMPLOYEE),
    ).order_by('last_name', 'username')

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Статьи и модерация', None),
        ),
        'articles': articles_qs.order_by('-updated_at', '-id'),
        'status_choices': Article.STATUS_CHOICES,
        'access_choices': Article.ACCESS_CHOICES,
        'categories': Category.objects.all(),
        'industries': Industry.objects.all(),
        'authors': authors,
        'selected_query': query,
        'selected_status': status,
        'selected_category': category_slug,
        'selected_industry': industry_slug,
        'selected_access': access_level,
        'selected_author': author_id,
    }
    return render(request, 'admin_panel/articles.html', context)


@admin_required
@require_POST
def article_status_view(request, pk):
    """Быстрая смена статуса отдельной статьи администратором."""
    article = get_object_or_404(Article, pk=pk)
    new_status = request.POST.get('status', '').strip()
    valid_statuses = dict(Article.STATUS_CHOICES)
    if new_status not in valid_statuses:
        messages.error(request, 'Выбран некорректный статус.')
        return redirect('admin_panel:articles')

    article.status = new_status
    if new_status == Article.STATUS_PUBLISHED and not article.published_at:
        article.published_at = timezone.now()
    article.save(update_fields=['status', 'published_at', 'updated_at'])

    if article.author_id != request.user.id:
        Notification.objects.create(
            recipient=article.author,
            sender=request.user,
            title=f'Изменён статус статьи «{article.title}»',
            message=f'Новый статус материала: {article.get_status_display()}.',
            level=Notification.LEVEL_INFO,
            link=f'/knowledge/{article.slug}/',
        )

    AuditLog.record(
        request=request,
        action=f'Смена статуса статьи ({article.get_status_display()})',
        object_type='Article',
        object_repr=article.title,
    )
    messages.success(
        request,
        f'Статус статьи «{article.title}» изменён на «{article.get_status_display()}».',
    )
    return redirect('admin_panel:articles')


@admin_required
@require_POST
def articles_bulk_view(request):
    """Массовые действия над выбранными статьями в админ-панели."""
    selected_ids = [
        int(item)
        for item in request.POST.getlist('selected_ids')
        if item.isdigit()
    ]
    bulk_action = request.POST.get('bulk_action', '').strip()

    if not selected_ids:
        messages.warning(request, 'Выберите хотя бы одну статью.')
        return redirect('admin_panel:articles')

    queryset = Article.objects.filter(pk__in=selected_ids)
    count = queryset.count()
    if count == 0:
        messages.warning(request, 'Выбранные статьи не найдены.')
        return redirect('admin_panel:articles')

    now = timezone.now()
    if bulk_action == 'publish':
        articles_to_notify = list(queryset.select_related('author'))
        queryset.filter(published_at__isnull=True).update(published_at=now)
        queryset.update(status=Article.STATUS_PUBLISHED, updated_at=now)
        for art in articles_to_notify:
            if art.author_id != request.user.id:
                Notification.objects.create(
                    recipient=art.author,
                    sender=request.user,
                    title=f'Статья «{art.title}» опубликована',
                    message='Администратор опубликовал ваш материал в базе знаний.',
                    level=Notification.LEVEL_SUCCESS,
                    link=f'/knowledge/{art.slug}/',
                )
        action_label = 'Массовая публикация статей'
        msg = f'Опубликовано выбранных статей: {count}.'
    elif bulk_action == 'archive':
        queryset.update(status=Article.STATUS_ARCHIVED, updated_at=now)
        action_label = 'Массовая архивация статей'
        msg = f'Переведено в архив статей: {count}.'
    elif bulk_action in ('set_public', 'set_client', 'set_internal'):
        access_map = {
            'set_public': (Article.ACCESS_PUBLIC, 'Публичный'),
            'set_client': (Article.ACCESS_CLIENT, 'Для клиентов и сотрудников'),
            'set_internal': (Article.ACCESS_INTERNAL, 'Внутренний'),
        }
        new_access, label = access_map[bulk_action]
        queryset.update(access_level=new_access, updated_at=now)
        action_label = f'Массовая смена доступа ({label})'
        msg = f'Уровень доступа «{label}» установлен для статей: {count}.'
    else:
        messages.error(request, 'Выберите действие из списка.')
        return redirect('admin_panel:articles')

    AuditLog.record(
        request=request,
        action=action_label,
        object_type='Article',
        object_repr=f'Выбрано статей: {count}',
        details=f'ID статей: {", ".join(str(pk) for pk in selected_ids)}',
    )
    messages.success(request, msg)
    return redirect('admin_panel:articles')
