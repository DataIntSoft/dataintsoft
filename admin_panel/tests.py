import io
import shutil
import tempfile

from openpyxl import load_workbook
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.models import FeedbackMessage, Notification
from knowledge.models import Article, Category, Tag
from users.models import User


class AdminPanelTests(TestCase):
    """Тесты панели администратора, прав доступа и массовых действий."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_media = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_media, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            call_command('seed_data', verbosity=0)
        self.client = Client(HTTP_HOST='localhost')

    def test_admin_pages_denied_for_non_admins(self):
        admin_urls = [
            '/admin-panel/',
            '/admin-panel/articles/',
            '/admin-panel/users/',
            '/admin-panel/taxonomy/',
            '/admin-panel/feedback/',
            '/admin-panel/audit/',
        ]
        for username, password in (
            ('expert_volkov', 'ExpertPass123!'),
            ('employee_sokolova', 'StaffPass123!'),
            ('client_petrov', 'ClientPass123!'),
        ):
            self.client.login(username=username, password=password)
            for url in admin_urls:
                self.assertEqual(self.client.get(url).status_code, 403, url)

        self.client.login(username='admin_neva', password='AdminPass123!')
        for url in admin_urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_admin_bulk_articles_and_xlsx_export(self):
        self.client.login(username='admin_neva', password='AdminPass123!')
        ids = list(Article.objects.values_list('pk', flat=True)[:2])

        self.client.post(
            reverse('admin_panel:articles_bulk'),
            {'bulk_action': 'archive', 'selected_ids': ids},
        )
        self.assertEqual(
            Article.objects.filter(
                pk__in=ids,
                status=Article.STATUS_ARCHIVED,
            ).count(),
            2,
        )

        self.client.post(
            reverse('admin_panel:articles_bulk'),
            {'bulk_action': 'publish', 'selected_ids': ids},
        )
        self.assertEqual(
            Article.objects.filter(
                pk__in=ids,
                status=Article.STATUS_PUBLISHED,
            ).count(),
            2,
        )

        resp_xlsx = self.client.post(
            reverse('admin_panel:articles_bulk'),
            {'bulk_action': 'export_xlsx', 'selected_ids': ids},
        )
        self.assertEqual(resp_xlsx.status_code, 200)
        wb = load_workbook(io.BytesIO(resp_xlsx.content))
        self.assertEqual(wb.active.max_row, 3)

    def test_admin_users_taxonomy_and_feedback_actions(self):
        self.client.login(username='admin_neva', password='AdminPass123!')
        target = User.objects.get(username='client_petrov')

        self.client.post(
            reverse('admin_panel:users_bulk'),
            {
                'bulk_action': 'notify',
                'selected_ids': [target.pk],
                'notif_title': 'Тестовая рассылка',
                'notif_message': 'Проверка массового уведомления',
            },
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=target,
                title='Тестовая рассылка',
            ).exists(),
        )

        self.client.post(
            reverse('admin_panel:taxonomy_save', args=['tag']),
            {'name': 'AuditTag'},
        )
        self.assertTrue(Tag.objects.filter(name='AuditTag').exists())

        used_cat = Category.objects.first()
        resp_prot = self.client.post(
            reverse(
                'admin_panel:taxonomy_delete', args=['category', used_cat.pk],
            ),
            follow=True,
        )
        self.assertIn(
            'используется в статьях', resp_prot.content.decode('utf-8'),
        )

        fb = FeedbackMessage.objects.first()
        self.client.post(
            reverse('admin_panel:feedback_bulk'),
            {'bulk_action': 'close_selected', 'selected_ids': [fb.pk]},
        )
        fb.refresh_from_db()
        self.assertEqual(fb.status, FeedbackMessage.STATUS_CLOSED)
