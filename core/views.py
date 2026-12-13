from django.contrib import messages
from django.shortcuts import redirect, render

from knowledge.services import get_accessible_articles

from .breadcrumbs import build_breadcrumbs
from .forms import FeedbackForm
from .models import AuditLog


def home_view(request):
    """Главная страница информационного сервиса управления знаниями."""
    directions = [
        {
            'title': 'Развитие и администрирование баз данных',
            'description': (
                'Проектирование, оптимизация SQL-запросов, миграция и '
                'обеспечение отказоустойчивости СУБД PostgreSQL и '
                'корпоративных хранилищ.'
            ),
            'tag': 'PostgreSQL / SQL',
        },
        {
            'title': 'Управление данными и интеграция (ETL / MDM)',
            'description': (
                'Построение конвейеров загрузки данных, очистка, '
                'дедупликация и ведение мастер-данных в распределённых '
                'системах.'
            ),
            'tag': 'DWH / MDM',
        },
        {
            'title': 'Собственная разработка и ПО партнёров',
            'description': (
                'Документация по собственным программным продуктам компании '
                'и решениям технологических партнёров для заказчиков.'
            ),
            'tag': 'Разработка ПО',
        },
    ]

    industries = [
        {
            'name': 'Ретейл',
            'details': (
                'Консолидация данных кассовых узлов, управление товарными '
                'остатками и аналитика клиентского спроса.'
            ),
        },
        {
            'name': 'Банки',
            'details': (
                'Высоконагруженные базы данных, витрины отчётности, контроль '
                'качества клиентских и транзакционных данных.'
            ),
        },
        {
            'name': 'Финансы',
            'details': (
                'Аудит финансовых потоков, регламентированная отчётность и '
                'интеграция учётных систем.'
            ),
        },
        {
            'name': 'Медицина',
            'details': (
                'Хранение и защита медицинских реестров, обмен данными между '
                'информационными системами клиник.'
            ),
        },
    ]

    featured_articles = get_accessible_articles(request.user).filter(
        is_featured=True,
    )[:3]

    context = {
        'breadcrumbs': build_breadcrumbs(),
        'directions': directions,
        'industries': industries,
        'featured_articles': featured_articles,
    }
    return render(request, 'core/home.html', context)


def about_view(request):
    """Страница с информацией о компании ООО «Дата Интегрейшн Софтвер»."""
    company_facts = [
        (
            'Профиль деятельности',
            'Разработка программного обеспечения, развитие баз данных, '
            'проектирование систем управления данными и корпоративной '
            'интеграции.',
        ),
        (
            'Собственная разработка и партнёрское ПО',
            'В компании функционирует отдел собственной разработки, '
            'создающий тиражируемые решения, а также направление внедрения '
            'и сопровождения ПО сторонних вендоров для корпоративных '
            'клиентов.',
        ),
        (
            'Ключевые отрасли',
            'Ретейл, банковский сектор, финансовые организации и '
            'медицинские учреждения.',
        ),
        (
            'Назначение сервиса',
            'Централизованное накопление, систематизация и быстрый поиск '
            'технических регламентов, архитектурных решений, документации '
            'по продуктам и проектного опыта сотрудников.',
        ),
    ]

    context = {
        'breadcrumbs': build_breadcrumbs(('О компании', None)),
        'company_facts': company_facts,
    }
    return render(request, 'core/about.html', context)


def feedback_view(request):
    """Страница обратной связи с сохранением обращения в БД."""
    initial = {}
    if request.user.is_authenticated:
        initial = {
            'sender_name': request.user.get_display_name(),
            'sender_email': request.user.email,
            'company': request.user.department,
        }

    if request.method == 'POST':
        form = FeedbackForm(request.POST, request.FILES)
        if form.is_valid():
            feedback = form.save(commit=False)
            if request.user.is_authenticated:
                feedback.user = request.user
            feedback.save()
            AuditLog.record(
                request=request,
                action='Отправлено обращение',
                object_type='FeedbackMessage',
                object_repr=feedback.subject,
            )
            messages.success(
                request,
                'Ваше обращение успешно отправлено и принято в работу.',
            )
            return redirect('core:feedback')
        messages.error(
            request,
            'Не удалось отправить обращение. Проверьте заполненные поля.',
        )
    else:
        form = FeedbackForm(initial=initial)

    context = {
        'breadcrumbs': build_breadcrumbs(('Обратная связь', None)),
        'form': form,
    }
    return render(request, 'core/feedback.html', context)
