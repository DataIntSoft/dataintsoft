from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, resolve_url

from .models import User


def user_has_role(user, roles):
    """Проверяет наличие одной из допустимых ролей у пользователя."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.role in roles


def role_required(*roles):
    """Декоратор для ограничения доступа к представлению по ролям."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(
                    request,
                    'Для доступа к этому разделу необходимо войти в систему.',
                )
                return redirect(
                    f'{resolve_url(settings.LOGIN_URL)}?next={request.path}',
                )
            if not user_has_role(request.user, roles):
                raise PermissionDenied(
                    'Недостаточно прав для доступа к этому разделу.',
                )
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def admin_required(view_func):
    """Доступ только для администратора системы."""
    return role_required(User.ROLE_ADMIN)(view_func)


def expert_or_admin_required(view_func):
    """Доступ для эксперта и администратора."""
    return role_required(User.ROLE_ADMIN, User.ROLE_EXPERT)(view_func)


def staff_required(view_func):
    """Доступ для внутренних сотрудников, экспертов и администратора."""
    return role_required(
        User.ROLE_ADMIN,
        User.ROLE_EXPERT,
        User.ROLE_EMPLOYEE,
    )(view_func)


class RoleRequiredMixin:
    """Миксин проверки ролей для классовых представлений."""

    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(
                request,
                'Для доступа к этому разделу необходимо войти в систему.',
            )
            return redirect(
                f'{resolve_url(settings.LOGIN_URL)}?next={request.path}',
            )
        if not user_has_role(request.user, self.allowed_roles):
            raise PermissionDenied(
                'Недостаточно прав для доступа к этому разделу.',
            )
        return super().dispatch(request, *args, **kwargs)


def can_create_article(user):
    """Разрешено ли пользователю создавать и редактировать статьи."""
    return user_has_role(user, (User.ROLE_ADMIN, User.ROLE_EXPERT))


def can_edit_article(user, article):
    """Проверяет право на редактирование конкретной статьи."""
    if not user or not user.is_authenticated:
        return False
    if user.is_admin_role:
        return True
    return user.is_expert_role and article.author_id == user.id


def can_export_reports(user):
    """Проверяет право на выгрузку табличных отчётов в XLSX."""
    return user_has_role(
        user,
        (User.ROLE_ADMIN, User.ROLE_EXPERT, User.ROLE_EMPLOYEE),
    )
