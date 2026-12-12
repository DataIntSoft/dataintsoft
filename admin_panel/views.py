from django.db.models import Count
from django.shortcuts import render

from core.breadcrumbs import build_breadcrumbs
from core.models import AuditLog, FeedbackMessage
from knowledge.models import Article, Attachment, Industry, SoftwareProduct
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
