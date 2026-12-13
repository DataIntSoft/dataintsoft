from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, FeedbackMessage, Notification
from core.utils import resolve_sort
from knowledge.exporters import export_articles_to_xlsx, export_users_to_xlsx
from knowledge.models import (
    Article,
    Attachment,
    Category,
    Industry,
    SoftwareProduct,
    Tag,
)
from knowledge.services import filter_articles, generate_unique_slug
from users.models import User
from users.permissions import admin_required

from .forms import (
    CategoryForm,
    IndustryForm,
    SoftwareProductForm,
    TagForm,
)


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
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'updated': ('-updated_at', '-id'),
        'views': ('-views_count', '-id'),
        'title': ('title', 'id'),
        'status': ('status', '-updated_at'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'updated')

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

    articles_qs = articles_qs.order_by(*order_fields)
    page_obj = Paginator(articles_qs, 15).get_page(request.GET.get('page'))

    authors = User.objects.filter(
        role__in=(User.ROLE_ADMIN, User.ROLE_EXPERT, User.ROLE_EMPLOYEE),
    ).order_by('last_name', 'username')

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Статьи и модерация', None),
        ),
        'articles': page_obj,
        'page_obj': page_obj,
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
        'selected_sort': selected_sort,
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
    elif bulk_action == 'export_xlsx':
        articles_to_export = queryset.select_related(
            'category',
            'industry',
            'product',
            'author',
        ).order_by('-updated_at', '-id')
        buffer = export_articles_to_xlsx(articles_to_export)
        AuditLog.record(
            request=request,
            action='Массовый экспорт статей в XLSX',
            object_type='Article',
            object_repr=f'Выбрано статей: {count}',
        )
        response = HttpResponse(
            buffer.getvalue(),
            content_type=(
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            ),
        )
        response['Content-Disposition'] = (
            'attachment; filename="dataintsoft_selected_articles.xlsx"'
        )
        return response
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


@admin_required
def users_view(request):
    """Управление пользователями, ролями и массовая рассылка уведомлений."""
    query = request.GET.get('q', '').strip()
    role = request.GET.get('role', '').strip()
    status = request.GET.get('status', '').strip()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'id': ('id',),
        'username': ('username',),
        'role': ('role', 'username'),
        'newest': ('-date_joined', '-id'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'id')

    users_qs = User.objects.annotate(
        articles_count=Count('articles', distinct=True),
        files_count=Count('uploaded_files', distinct=True),
    )

    if query:
        users_qs = users_qs.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(department__icontains=query),
        )
    if role:
        users_qs = users_qs.filter(role=role)
    if status == 'active':
        users_qs = users_qs.filter(is_active=True)
    elif status == 'blocked':
        users_qs = users_qs.filter(is_active=False)

    users_qs = users_qs.order_by(*order_fields)
    page_obj = Paginator(users_qs, 15).get_page(request.GET.get('page'))

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Пользователи и роли', None),
        ),
        'users_list': page_obj,
        'page_obj': page_obj,
        'role_choices': User.ROLE_CHOICES,
        'level_choices': Notification.LEVEL_CHOICES,
        'selected_query': query,
        'selected_role': role,
        'selected_status': status,
        'selected_sort': selected_sort,
    }
    return render(request, 'admin_panel/users.html', context)


@admin_required
@require_POST
def user_role_view(request, pk):
    """Изменение роли конкретного пользователя администратором."""
    target = get_object_or_404(User, pk=pk)
    new_role = request.POST.get('role', '').strip()
    valid_roles = dict(User.ROLE_CHOICES)

    if new_role not in valid_roles:
        messages.error(request, 'Указана недопустимая роль.')
        return redirect('admin_panel:users')

    if target.pk == request.user.pk and new_role != User.ROLE_ADMIN:
        messages.warning(
            request,
            'Нельзя снять роль администратора с собственной учётной записи.',
        )
        return redirect('admin_panel:users')

    target.role = new_role
    if not target.is_superuser:
        target.is_staff = new_role == User.ROLE_ADMIN
    target.save(update_fields=['role', 'is_staff'])

    if target.pk != request.user.pk:
        Notification.objects.create(
            recipient=target,
            sender=request.user,
            title='Изменена ваша роль в системе',
            message=f'Назначена новая роль: {target.get_role_display()}.',
            level=Notification.LEVEL_INFO,
            link='/cabinet/activity/',
        )

    AuditLog.record(
        request=request,
        action=f'Смена роли ({target.get_role_display()})',
        object_type='User',
        object_repr=target.username,
    )
    messages.success(
        request,
        f'Роль пользователя {target.username} изменена на «{target.get_role_display()}».',
    )
    return redirect('admin_panel:users')


@admin_required
@require_POST
def users_bulk_view(request):
    """Массовые действия над пользователями и отправка уведомлений."""
    selected_ids = [
        int(item)
        for item in request.POST.getlist('selected_ids')
        if item.isdigit()
    ]
    bulk_action = request.POST.get('bulk_action', '').strip()

    if not selected_ids:
        messages.warning(request, 'Выберите хотя бы одного пользователя.')
        return redirect('admin_panel:users')

    queryset = User.objects.filter(pk__in=selected_ids)
    if not queryset.exists():
        messages.warning(request, 'Выбранные пользователи не найдены.')
        return redirect('admin_panel:users')

    if bulk_action == 'activate':
        count = queryset.update(is_active=True)
        AuditLog.record(
            request=request,
            action='Массовая активация пользователей',
            object_type='User',
            object_repr=f'Пользователей: {count}',
        )
        messages.success(request, f'Активировано пользователей: {count}.')
    elif bulk_action == 'block':
        to_block = queryset.exclude(pk=request.user.pk)
        count = to_block.update(is_active=False)
        AuditLog.record(
            request=request,
            action='Массовая блокировка пользователей',
            object_type='User',
            object_repr=f'Пользователей: {count}',
        )
        if request.user.pk in selected_ids:
            messages.warning(
                request,
                f'Заблокировано пользователей: {count} (текущий админ пропущен).',
            )
        else:
            messages.success(request, f'Заблокировано пользователей: {count}.')
    elif bulk_action == 'notify':
        title = request.POST.get('notif_title', '').strip()
        body = request.POST.get('notif_message', '').strip()
        level = request.POST.get('notif_level', Notification.LEVEL_INFO).strip()
        if level not in dict(Notification.LEVEL_CHOICES):
            level = Notification.LEVEL_INFO

        if not title or not body:
            messages.error(
                request,
                'Для рассылки укажите заголовок и текст уведомления.',
            )
            return redirect('admin_panel:users')

        recipients = list(queryset)
        Notification.objects.bulk_create(
            [
                Notification(
                    recipient=recipient,
                    sender=request.user,
                    title=title,
                    message=body,
                    level=level,
                    link='/cabinet/notifications/',
                )
                for recipient in recipients
            ],
        )
        AuditLog.record(
            request=request,
            action='Массовая отправка уведомлений',
            object_type='Notification',
            object_repr=title,
            details=f'Получателей: {len(recipients)}',
        )
        messages.success(
            request,
            f'Уведомление отправлено пользователям: {len(recipients)}.',
        )
    else:
        messages.error(request, 'Выберите массовое действие из списка.')

    return redirect('admin_panel:users')


TAXONOMY_ENTITIES = {
    'industry': (Industry, IndustryForm, 'name', 'Отрасль'),
    'category': (Category, CategoryForm, 'name', 'Категория'),
    'tag': (Tag, TagForm, 'name', 'Тег'),
    'product': (
        SoftwareProduct,
        SoftwareProductForm,
        'name',
        'Программный продукт',
    ),
}


@admin_required
def taxonomy_view(request):
    """Управление отраслями, категориями, тегами и программными продуктами."""
    query = request.GET.get('q', '').strip()
    edit_entity = request.GET.get('edit_entity', '').strip()
    edit_id = request.GET.get('edit_id', '').strip()

    edit_instances = {}
    if edit_entity in TAXONOMY_ENTITIES and edit_id.isdigit():
        model_cls = TAXONOMY_ENTITIES[edit_entity][0]
        edit_instances[edit_entity] = model_cls.objects.filter(
            pk=int(edit_id),
        ).first()

    industries_qs = Industry.objects.annotate(
        articles_count=Count('articles', distinct=True),
    )
    categories_qs = Category.objects.select_related('parent').annotate(
        articles_count=Count('articles', distinct=True),
    )
    tags_qs = Tag.objects.annotate(
        articles_count=Count('articles', distinct=True),
    )
    products_qs = SoftwareProduct.objects.prefetch_related(
        'industries',
    ).annotate(
        articles_count=Count('articles', distinct=True),
    )

    if query:
        industries_qs = industries_qs.filter(name__icontains=query)
        categories_qs = categories_qs.filter(name__icontains=query)
        tags_qs = tags_qs.filter(name__icontains=query)
        products_qs = products_qs.filter(
            Q(name__icontains=query) | Q(vendor__icontains=query),
        )

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Справочники и ПО', None),
        ),
        'selected_query': query,
        'industries': industries_qs,
        'categories': categories_qs,
        'tags': tags_qs,
        'products': products_qs,
        'industry_form': IndustryForm(instance=edit_instances.get('industry')),
        'category_form': CategoryForm(instance=edit_instances.get('category')),
        'tag_form': TagForm(instance=edit_instances.get('tag')),
        'product_form': SoftwareProductForm(
            instance=edit_instances.get('product'),
        ),
        'edit_instances': edit_instances,
    }
    return render(request, 'admin_panel/taxonomy.html', context)


@admin_required
@require_POST
def taxonomy_save_view(request, entity):
    """Создание или обновление справочника в админ-панели."""
    if entity not in TAXONOMY_ENTITIES:
        messages.error(request, 'Неизвестный тип справочника.')
        return redirect('admin_panel:taxonomy')

    model_cls, form_cls, title_attr, label = TAXONOMY_ENTITIES[entity]
    item_id = request.POST.get('item_id', '').strip()
    instance = None
    if item_id.isdigit():
        instance = get_object_or_404(model_cls, pk=int(item_id))

    form = form_cls(request.POST, instance=instance)
    if form.is_valid():
        obj = form.save(commit=False)
        if not obj.slug:
            obj.slug = generate_unique_slug(
                getattr(obj, title_attr),
                model_cls,
                instance_pk=obj.pk,
            )
        obj.save()
        form.save_m2m()

        action_name = (
            f'Обновлён справочник ({label})'
            if instance
            else f'Добавлен справочник ({label})'
        )
        AuditLog.record(
            request=request,
            action=action_name,
            object_type=model_cls.__name__,
            object_repr=getattr(obj, title_attr),
        )
        messages.success(
            request,
            f'{label} «{getattr(obj, title_attr)}» сохранён.',
        )
    else:
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, f'{label}: {err}')

    return redirect('admin_panel:taxonomy')


@admin_required
@require_POST
def taxonomy_delete_view(request, entity, pk):
    """Удаление элемента справочника с защитой от связанных записей."""
    if entity not in TAXONOMY_ENTITIES:
        messages.error(request, 'Неизвестный тип справочника.')
        return redirect('admin_panel:taxonomy')

    model_cls, _, title_attr, label = TAXONOMY_ENTITIES[entity]
    obj = get_object_or_404(model_cls, pk=pk)
    obj_name = getattr(obj, title_attr)

    try:
        obj.delete()
    except ProtectedError:
        messages.error(
            request,
            f'Нельзя удалить «{obj_name}»: элемент используется в статьях.',
        )
        return redirect('admin_panel:taxonomy')

    AuditLog.record(
        request=request,
        action=f'Удалён справочник ({label})',
        object_type=model_cls.__name__,
        object_repr=obj_name,
    )
    messages.info(request, f'{label} «{obj_name}» удалён.')
    return redirect('admin_panel:taxonomy')


@admin_required
def feedback_view(request):
    """Реестр обращений обратной связи с фильтрацией и обработкой."""
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    topic = request.GET.get('topic', '').strip()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'newest': ('-created_at', '-id'),
        'status': ('status', '-created_at'),
        'subject': ('subject', 'id'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'newest')

    feedback_qs = FeedbackMessage.objects.select_related(
        'user',
        'assigned_to',
    ).all()
    if query:
        feedback_qs = feedback_qs.filter(
            Q(subject__icontains=query)
            | Q(sender_name__icontains=query)
            | Q(sender_email__icontains=query)
            | Q(company__icontains=query)
            | Q(message__icontains=query),
        )
    if status:
        feedback_qs = feedback_qs.filter(status=status)
    if topic:
        feedback_qs = feedback_qs.filter(topic=topic)

    feedback_qs = feedback_qs.order_by(*order_fields)
    page_obj = Paginator(feedback_qs, 15).get_page(request.GET.get('page'))

    staff_users = User.objects.filter(
        role__in=(User.ROLE_ADMIN, User.ROLE_EXPERT, User.ROLE_EMPLOYEE),
        is_active=True,
    ).order_by('last_name', 'username')

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Обращения обратной связи', None),
        ),
        'feedback_list': page_obj,
        'page_obj': page_obj,
        'staff_users': staff_users,
        'status_choices': FeedbackMessage.STATUS_CHOICES,
        'topic_choices': FeedbackMessage.TOPIC_CHOICES,
        'selected_query': query,
        'selected_status': status,
        'selected_topic': topic,
        'selected_sort': selected_sort,
    }
    return render(request, 'admin_panel/feedback.html', context)


@admin_required
@require_POST
def feedback_update_view(request, pk):
    """Обновление статуса, ответственного и ответа по обращению."""
    item = get_object_or_404(FeedbackMessage, pk=pk)
    new_status = request.POST.get('status', item.status).strip()
    assigned_id = request.POST.get('assigned_to', '').strip()
    reply_text = request.POST.get('admin_reply', '').strip()

    if new_status in dict(FeedbackMessage.STATUS_CHOICES):
        item.status = new_status

    old_assigned_id = item.assigned_to_id
    if assigned_id.isdigit():
        item.assigned_to = User.objects.filter(pk=int(assigned_id)).first()
    else:
        item.assigned_to = None

    item.admin_reply = reply_text
    item.save()

    if item.user_id:
        Notification.objects.create(
            recipient=item.user,
            sender=request.user,
            title=f'Обновление по обращению «{item.subject}»',
            message=(
                f'Статус: {item.get_status_display()}. '
                f'{reply_text[:120] if reply_text else ""}'
            ).strip(),
            level=Notification.LEVEL_INFO,
            link='/cabinet/materials/',
        )

    if (
        item.assigned_to_id
        and item.assigned_to_id != old_assigned_id
        and item.assigned_to_id != request.user.id
    ):
        Notification.objects.create(
            recipient=item.assigned_to,
            sender=request.user,
            title=f'Назначено обращение «{item.subject}»',
            message=f'Отправитель: {item.sender_name}.',
            level=Notification.LEVEL_WARNING,
            link='/admin-panel/feedback/',
        )

    AuditLog.record(
        request=request,
        action=f'Обработка обращения ({item.get_status_display()})',
        object_type='FeedbackMessage',
        object_repr=item.subject,
    )
    messages.success(request, f'Обращение «{item.subject}» обновлено.')
    return redirect('admin_panel:feedback')


@admin_required
@require_POST
def feedback_bulk_view(request):
    """Массовые действия над обращениями обратной связи."""
    selected_ids = [
        int(item)
        for item in request.POST.getlist('selected_ids')
        if item.isdigit()
    ]
    bulk_action = request.POST.get('bulk_action', '').strip()

    if not selected_ids:
        messages.warning(request, 'Выберите хотя бы одно обращение.')
        return redirect('admin_panel:feedback')

    queryset = FeedbackMessage.objects.filter(pk__in=selected_ids)
    count = queryset.count()
    if count == 0:
        messages.warning(request, 'Выбранные обращения не найдены.')
        return redirect('admin_panel:feedback')

    now = timezone.now()
    if bulk_action == 'mark_in_progress':
        queryset.update(status=FeedbackMessage.STATUS_IN_PROGRESS, updated_at=now)
        action_label = 'Массовый перевод обращений в работу'
        msg = f'Переведено в работу обращений: {count}.'
    elif bulk_action == 'mark_resolved':
        queryset.update(status=FeedbackMessage.STATUS_RESOLVED, updated_at=now)
        action_label = 'Массовое решение обращений'
        msg = f'Отмечено решёнными обращений: {count}.'
    elif bulk_action == 'close_selected':
        queryset.update(status=FeedbackMessage.STATUS_CLOSED, updated_at=now)
        action_label = 'Массовое закрытие обращений'
        msg = f'Закрыто обращений: {count}.'
    elif bulk_action == 'assign_specialist':
        assignee_id = request.POST.get('bulk_assignee', '').strip()
        assignee = (
            User.objects.filter(pk=int(assignee_id)).first()
            if assignee_id.isdigit()
            else None
        )
        if not assignee:
            messages.error(request, 'Выберите ответственного специалиста.')
            return redirect('admin_panel:feedback')
        queryset.update(assigned_to=assignee, updated_at=now)
        action_label = f'Массовое назначение ответственного ({assignee.username})'
        msg = f'Назначен ответственный ({assignee.get_display_name()}) для обращений: {count}.'
    else:
        messages.error(request, 'Выберите массовое действие.')
        return redirect('admin_panel:feedback')

    AuditLog.record(
        request=request,
        action=action_label,
        object_type='FeedbackMessage',
        object_repr=f'Обращений: {count}',
    )
    messages.success(request, msg)
    return redirect('admin_panel:feedback')


@admin_required
def audit_view(request):
    """Журнал аудита действий и контроль загруженных файлов."""
    query = request.GET.get('q', '').strip()
    user_id = request.GET.get('user_id', '').strip()
    object_type = request.GET.get('object_type', '').strip()

    logs_qs = AuditLog.objects.select_related('user').all()
    if query:
        logs_qs = logs_qs.filter(
            Q(action__icontains=query)
            | Q(object_repr__icontains=query)
            | Q(details__icontains=query)
            | Q(user__username__icontains=query),
        )
    if user_id.isdigit():
        logs_qs = logs_qs.filter(user_id=int(user_id))
    if object_type:
        logs_qs = logs_qs.filter(object_type=object_type)

    file_q = request.GET.get('file_q', '').strip()
    ext = request.GET.get('ext', '').strip().lower()
    visibility = request.GET.get('visibility', '').strip()

    files_qs = Attachment.objects.select_related('article', 'uploaded_by').all()
    if file_q:
        files_qs = files_qs.filter(
            Q(title__icontains=file_q)
            | Q(article__title__icontains=file_q)
            | Q(uploaded_by__username__icontains=file_q),
        )
    if ext:
        files_qs = files_qs.filter(file_ext=ext)
    if visibility == 'public':
        files_qs = files_qs.filter(is_public=True)
    elif visibility == 'private':
        files_qs = files_qs.filter(is_public=False)

    total_bytes = sum(f.file_size or 0 for f in files_qs)
    if total_bytes < 1024:
        total_size_display = f'{total_bytes} Б'
    elif total_bytes < 1024 * 1024:
        total_size_display = f'{total_bytes / 1024:.1f} КБ'
    else:
        total_size_display = f'{total_bytes / (1024 * 1024):.1f} МБ'

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Панель администратора', '/admin-panel/'),
            ('Журнал аудита и файлы', None),
        ),
        'logs': logs_qs[:100],
        'users_filter': User.objects.order_by('username'),
        'object_types': (
            AuditLog.objects.exclude(object_type='')
            .values_list('object_type', flat=True)
            .distinct()
            .order_by('object_type')
        ),
        'files': files_qs,
        'available_exts': (
            Attachment.objects.exclude(file_ext='')
            .values_list('file_ext', flat=True)
            .distinct()
            .order_by('file_ext')
        ),
        'total_size_display': total_size_display,
        'selected_query': query,
        'selected_user': user_id,
        'selected_object_type': object_type,
        'selected_file_q': file_q,
        'selected_ext': ext,
        'selected_visibility': visibility,
    }
    return render(request, 'admin_panel/audit.html', context)


@admin_required
@require_POST
def files_bulk_view(request):
    """Массовые операции над загруженными файлами."""
    selected_ids = [
        int(item)
        for item in request.POST.getlist('selected_ids')
        if item.isdigit()
    ]
    bulk_action = request.POST.get('bulk_action', '').strip()

    if not selected_ids:
        messages.warning(request, 'Выберите хотя бы один файл.')
        return redirect('admin_panel:audit')

    queryset = Attachment.objects.filter(pk__in=selected_ids)
    count = queryset.count()
    if count == 0:
        messages.warning(request, 'Выбранные файлы не найдены.')
        return redirect('admin_panel:audit')

    if bulk_action == 'make_public':
        queryset.update(is_public=True)
        action_label = 'Массовая публикация файлов'
        msg = f'Открыто в библиотеке файлов: {count}.'
    elif bulk_action == 'make_private':
        queryset.update(is_public=False)
        action_label = 'Массовое скрытие файлов'
        msg = f'Скрыто из общей библиотеки файлов: {count}.'
    elif bulk_action == 'delete_files':
        for att in queryset:
            if att.file:
                att.file.delete(save=False)
        queryset.delete()
        action_label = 'Массовое удаление файлов'
        msg = f'Удалено файлов: {count}.'
    else:
        messages.error(request, 'Выберите действие из списка.')
        return redirect('admin_panel:audit')

    AuditLog.record(
        request=request,
        action=action_label,
        object_type='Attachment',
        object_repr=f'Файлов: {count}',
    )
    messages.success(request, msg)
    return redirect('admin_panel:audit')


@admin_required
def users_export_xlsx_view(request):
    """Выгрузка списка пользователей и их ролей в формате XLSX."""
    users_qs = User.objects.order_by('id')
    buffer = export_users_to_xlsx(users_qs)
    AuditLog.record(
        request=request,
        action='Экспорт пользователей в XLSX',
        object_type='User',
        object_repr=f'Пользователей: {users_qs.count()}',
    )
    response = HttpResponse(
        buffer.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        ),
    )
    response['Content-Disposition'] = (
        'attachment; filename="dataintsoft_users.xlsx"'
    )
    return response
