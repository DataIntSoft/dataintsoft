from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, Notification

from .forms import LoginForm, RegisterForm
from .models import User


def login_view(request):
    """Авторизация пользователя в системе."""
    if request.user.is_authenticated:
        return redirect('core:home')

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
            return redirect('core:home')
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
        return redirect('core:home')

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
            return redirect('core:home')
        messages.error(request, 'Проверьте правильность заполнения полей.')
    else:
        form = RegisterForm()

    context = {
        'breadcrumbs': build_breadcrumbs(('Регистрация', None)),
        'form': form,
    }
    return render(request, 'users/register.html', context)
