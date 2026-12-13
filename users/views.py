from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, FeedbackMessage, Notification
from core.utils import resolve_sort
from knowledge.forms import ArticleForm, AttachmentUploadForm
from knowledge.models import Article, Attachment, Category, Industry
from knowledge.services import (
    generate_unique_slug,
    get_accessible_articles,
    save_article_with_version,
)

from .forms import (
    KnowledgeRequestForm,
    LoginForm,
    ProfileUpdateForm,
    RegisterForm,
)
from .models import User
from .permissions import (
    can_create_article,
    can_edit_article,
    expert_or_admin_required,
)


def login_view(request):
    """Авторизация пользователя в системе."""
    if request.user.is_authenticated:
        return redirect('users:cabinet')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            AuditLog.record(
                request=request,
                user=user,
                action='Вход в систему',
                object_type='User',
                object_repr=user.username,
            )
            messages.success(
                request,
                f'Добро пожаловать, {user.get_display_name()}!',
            )
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
            ):
                return redirect(next_url)
            return redirect('users:cabinet')
        messages.error(request, 'Неверный логин или пароль.')
    else:
        form = LoginForm(request)

    context = {
        'breadcrumbs': build_breadcrumbs(('Вход в систему', None)),
        'form': form,
        'next': next_url,
    }
    return render(request, 'users/login.html', context)


@require_POST
def logout_view(request):
    """Выход пользователя из учётной записи."""
    if request.user.is_authenticated:
        AuditLog.record(
            request=request,
            user=request.user,
            action='Выход из системы',
            object_type='User',
            object_repr=request.user.username,
        )
        logout(request)
        messages.info(request, 'Вы успешно вышли из учётной записи.')
    return redirect('core:home')


def register_view(request):
    """Регистрация нового пользователя."""
    if request.user.is_authenticated:
        return redirect('users:cabinet')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = User.ROLE_CLIENT
            user.save()
            login(request, user)

            Notification.objects.create(
                recipient=user,
                title='Регистрация завершена',
                message=(
                    'Вы зарегистрированы в сервисе управления знаниями '
                    'ООО «Дата Интегрейшн Софтвер».'
                ),
                level=Notification.LEVEL_SUCCESS,
                link='/knowledge/',
            )
            AuditLog.record(
                request=request,
                user=user,
                action='Регистрация пользователя',
                object_type='User',
                object_repr=user.username,
            )
            messages.success(
                request,
                'Регистрация выполнена. Добро пожаловать в сервис!',
            )
            return redirect('users:cabinet')
        messages.error(request, 'Проверьте правильность заполнения полей.')
    else:
        form = RegisterForm()

    context = {
        'breadcrumbs': build_breadcrumbs(('Регистрация', None)),
        'form': form,
    }
    return render(request, 'users/register.html', context)


@login_required
def cabinet_overview_view(request):
    """Главная страница личного кабинета и редактирование профиля."""
    user = request.user
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            AuditLog.record(
                request=request,
                action='Обновлён профиль пользователя',
                object_type='User',
                object_repr=user.username,
            )
            messages.success(request, 'Данные профиля сохранены.')
            return redirect('users:cabinet')
        messages.error(request, 'Не удалось сохранить изменения профиля.')
    else:
        form = ProfileUpdateForm(instance=user)

    context = {
        'breadcrumbs': build_breadcrumbs(('Личный кабинет', None)),
        'form': form,
        'bookmarks_count': user.bookmarks.count(),
        'unread_notifications': user.notifications.filter(
            is_read=False,
        ).count(),
        'files_count': user.uploaded_files.count(),
        'articles_count': user.articles.count(),
        'feedback_count': user.feedback_messages.count(),
    }
    return render(request, 'users/cabinet_overview.html', context)


@login_required
def cabinet_materials_view(request):
    """Личный кабинет: статьи эксперта или заявки сотрудника/клиента."""
    user = request.user
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    sort_param = request.GET.get('sort', '').strip()
    is_author_role = can_create_article(user)

    if is_author_role:
        sort_map = {
            'updated': ('-updated_at', '-id'),
            'title': ('title', 'id'),
            'status': ('status', '-updated_at'),
        }
        selected_sort, order_fields = resolve_sort(
            sort_param,
            sort_map,
            'updated',
        )
        items_qs = user.articles.select_related('category', 'industry').all()
        if query:
            items_qs = items_qs.filter(
                Q(title__icontains=query) | Q(summary__icontains=query),
            )
        if status:
            items_qs = items_qs.filter(status=status)

        context = {
            'breadcrumbs': build_breadcrumbs(
                ('Личный кабинет', '/cabinet/'),
                ('Мои статьи', None),
            ),
            'is_author_role': True,
            'articles': items_qs.order_by(*order_fields),
            'status_choices': Article.STATUS_CHOICES,
            'selected_query': query,
            'selected_status': status,
            'selected_sort': selected_sort,
        }
        return render(request, 'users/cabinet_materials.html', context)

    if request.method == 'POST':
        form = KnowledgeRequestForm(request.POST, request.FILES)
        if form.is_valid():
            req_msg = form.save(commit=False)
            req_msg.user = user
            req_msg.sender_name = user.get_display_name()
            req_msg.sender_email = (
                user.email or f'{user.username}@dataintsoft.local'
            )
            req_msg.company = user.department
            req_msg.save()
            AuditLog.record(
                request=request,
                action='Подан запрос из кабинета',
                object_type='FeedbackMessage',
                object_repr=req_msg.subject,
            )
            messages.success(
                request,
                (
                    'Запрос успешно отправлен и добавлен '
                    'в список ваших обращений.'
                ),
            )
            return redirect('users:cabinet_materials')
        messages.error(
            request, 'Проверьте правильность заполнения формы запроса.',
        )
    else:
        form = KnowledgeRequestForm(
            initial={'topic': FeedbackMessage.TOPIC_KNOWLEDGE},
        )

    requests_qs = user.feedback_messages.select_related('assigned_to').all()
    if query:
        requests_qs = requests_qs.filter(
            Q(subject__icontains=query) | Q(message__icontains=query),
        )
    if status:
        requests_qs = requests_qs.filter(status=status)

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Мои обращения и запросы', None),
        ),
        'is_author_role': False,
        'requests_list': requests_qs,
        'status_choices': FeedbackMessage.STATUS_CHOICES,
        'form': form,
        'selected_query': query,
        'selected_status': status,
    }
    return render(request, 'users/cabinet_materials.html', context)


def _handle_article_form(request, article=None):
    """Общая обработка создания и редактирования статьи в кабинете."""
    is_new = article is None
    if request.method == 'POST':
        form = ArticleForm(request.POST, request.FILES, instance=article)
        if form.is_valid():
            obj = form.save(commit=False)
            if is_new:
                obj.author = request.user
                obj.slug = generate_unique_slug(obj.title, Article)
            save_article_with_version(
                obj,
                editor=request.user,
                change_note=form.cleaned_data.get('change_note', ''),
                is_new=is_new,
            )
            form.save_m2m()

            uploaded = form.cleaned_data.get('attachment_file')
            if uploaded:
                att_title = form.cleaned_data.get(
                    'attachment_title',
                    '',
                ).strip()
                Attachment.objects.create(
                    article=obj,
                    uploaded_by=request.user,
                    title=att_title or uploaded.name,
                    file=uploaded,
                    is_public=(obj.access_level == Article.ACCESS_PUBLIC),
                )

            action_name = (
                'Создана статья' if is_new else 'Обновлена статья'
            )
            AuditLog.record(
                request=request,
                action=action_name,
                object_type='Article',
                object_repr=obj.title,
            )
            if is_new:
                messages.success(request, f'Статья «{obj.title}» создана.')
            else:
                messages.success(
                    request,
                    f'Статья «{obj.title}» обновлена (v{obj.version_number}).',
                )
            return redirect('users:cabinet_materials')
        messages.error(request, 'Проверьте правильность заполнения полей.')
    else:
        form = ArticleForm(instance=article)

    page_title = (
        'Создание новой статьи'
        if is_new
        else f'Редактирование: {article.title}'
    )
    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Мои статьи', '/cabinet/materials/'),
            ('Новая статья' if is_new else 'Редактирование', None),
        ),
        'form': form,
        'article': article,
        'is_new': is_new,
        'page_title': page_title,
    }
    return render(request, 'users/cabinet_article_form.html', context)


@expert_or_admin_required
def cabinet_article_create_view(request):
    """Создание новой статьи в личном кабинете эксперта/администратора."""
    return _handle_article_form(request, article=None)


@login_required
def cabinet_article_edit_view(request, pk):
    """Редактирование статьи в личном кабинете."""
    article = get_object_or_404(
        Article.objects.prefetch_related('attachments', 'tags'),
        pk=pk,
    )
    if not can_edit_article(request.user, article):
        raise PermissionDenied('Нет прав на редактирование этой статьи.')
    return _handle_article_form(request, article=article)


@login_required
def cabinet_bookmarks_view(request):
    """Избранные статьи пользователя с поиском и фильтрацией."""
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    industry_slug = request.GET.get('industry', '').strip()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'newest': ('-created_at', '-id'),
        'title': ('article__title', '-created_at'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'newest')

    bookmarks_qs = request.user.bookmarks.select_related(
        'article__category',
        'article__industry',
        'article__author',
    ).all()

    if query:
        bookmarks_qs = bookmarks_qs.filter(
            Q(article__title__icontains=query)
            | Q(article__summary__icontains=query),
        )
    if category_slug:
        bookmarks_qs = bookmarks_qs.filter(
            article__category__slug=category_slug,
        )
    if industry_slug:
        bookmarks_qs = bookmarks_qs.filter(
            article__industry__slug=industry_slug,
        )

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Избранные материалы', None),
        ),
        'bookmarks': bookmarks_qs.order_by(*order_fields),
        'categories': Category.objects.all(),
        'industries': Industry.objects.all(),
        'selected_query': query,
        'selected_category': category_slug,
        'selected_industry': industry_slug,
        'selected_sort': selected_sort,
    }
    return render(request, 'users/cabinet_bookmarks.html', context)


@login_required
def cabinet_notifications_view(request):
    """Уведомления пользователя с отметкой о прочтении."""
    if request.method == 'POST':
        action = request.POST.get('action', '').strip()
        if action == 'mark_all_read':
            updated = request.user.notifications.filter(
                is_read=False,
            ).update(is_read=True)
            messages.success(
                request,
                f'Отмечено как прочитанные: {updated}.',
            )
        elif action == 'mark_read':
            notif_id = request.POST.get('notification_id')
            if notif_id:
                request.user.notifications.filter(pk=notif_id).update(
                    is_read=True,
                )
                messages.info(request, 'Уведомление отмечено прочитанным.')
        elif action == 'mark_selected_read':
            selected_ids = request.POST.getlist('selected_ids')
            if selected_ids:
                updated = request.user.notifications.filter(
                    pk__in=selected_ids,
                    is_read=False,
                ).update(is_read=True)
                messages.success(
                    request,
                    f'Отмечено выбранных уведомлений: {updated}.',
                )
            else:
                messages.warning(request, 'Не выбрано ни одного уведомления.')
        return redirect('users:cabinet_notifications')

    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()

    notifications_qs = request.user.notifications.select_related(
        'sender',
    ).all()
    if query:
        notifications_qs = notifications_qs.filter(
            Q(title__icontains=query) | Q(message__icontains=query),
        )
    if status == 'unread':
        notifications_qs = notifications_qs.filter(is_read=False)
    elif status == 'read':
        notifications_qs = notifications_qs.filter(is_read=True)

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Уведомления', None),
        ),
        'notifications': notifications_qs,
        'selected_query': query,
        'selected_status': status,
    }
    return render(request, 'users/cabinet_notifications.html', context)


@login_required
def cabinet_files_view(request):
    """Загруженные пользователем файлы и форма загрузки в кабинете."""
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
                action='Загружен файл из кабинета',
                object_type='Attachment',
                object_repr=attachment.title,
            )
            messages.success(
                request,
                f'Файл «{attachment.title}» успешно загружен.',
            )
            return redirect('users:cabinet_files')
        messages.error(request, 'Проверьте параметры загружаемого файла.')
    else:
        form = AttachmentUploadForm(articles_qs=articles_qs)

    query = request.GET.get('q', '').strip()
    ext = request.GET.get('ext', '').strip().lower()
    sort_param = request.GET.get('sort', '').strip()

    sort_map = {
        'newest': ('-created_at', '-id'),
        'downloads': ('-downloads_count', '-id'),
        'title': ('title', 'id'),
    }
    selected_sort, order_fields = resolve_sort(sort_param, sort_map, 'newest')

    files_qs = request.user.uploaded_files.select_related('article').all()
    if query:
        files_qs = files_qs.filter(
            Q(title__icontains=query) | Q(article__title__icontains=query),
        )
    if ext:
        files_qs = files_qs.filter(file_ext=ext)
    files_qs = files_qs.order_by(*order_fields)

    available_exts = (
        request.user.uploaded_files.exclude(file_ext='')
        .values_list('file_ext', flat=True)
        .distinct()
        .order_by('file_ext')
    )

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Мои файлы', None),
        ),
        'form': form,
        'files': files_qs,
        'available_exts': available_exts,
        'selected_query': query,
        'selected_ext': ext,
    }
    return render(request, 'users/cabinet_files.html', context)


@login_required
def cabinet_activity_view(request):
    """История действий пользователя, права роли и смена пароля."""
    if request.method == 'POST':
        password_form = PasswordChangeForm(request.user, request.POST)
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            AuditLog.record(
                request=request,
                action='Изменён пароль',
                object_type='User',
                object_repr=user.username,
            )
            messages.success(request, 'Пароль успешно обновлён.')
            return redirect('users:cabinet_activity')
        messages.error(request, 'Не удалось изменить пароль. Проверьте поля.')
    else:
        password_form = PasswordChangeForm(request.user)

    for field in password_form.fields.values():
        field.widget.attrs.setdefault('class', 'form-control')

    query = request.GET.get('q', '').strip()
    logs_qs = request.user.audit_logs.all()
    if query:
        logs_qs = logs_qs.filter(
            Q(action__icontains=query) | Q(object_repr__icontains=query),
        )

    comments = request.user.comments.select_related('article').order_by(
        '-created_at',
    )[:10]

    context = {
        'breadcrumbs': build_breadcrumbs(
            ('Личный кабинет', '/cabinet/'),
            ('Активность и настройки', None),
        ),
        'password_form': password_form,
        'logs': logs_qs[:40],
        'comments': comments,
        'selected_query': query,
    }
    return render(request, 'users/cabinet_activity.html', context)
