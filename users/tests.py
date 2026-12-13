import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from knowledge.models import Article, Attachment, Category, Industry
from users.models import User


class AuthAndCabinetTests(TestCase):
    """Тесты регистрации, входа и страниц личного кабинета."""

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

    def test_register_login_logout_flow(self):
        resp_reg = self.client.post(
            reverse('users:register'),
            {
                'username': 'test_client_new',
                'email': 'newclient@example.com',
                'first_name': 'Ольга',
                'last_name': 'Смирнова',
                'department': 'ООО Банк',
                'position': 'Аналитик',
                'phone': '+79001112233',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!',
            },
            follow=True,
        )
        self.assertEqual(resp_reg.status_code, 200)
        created = User.objects.get(username='test_client_new')
        self.assertEqual(created.role, User.ROLE_CLIENT)

        self.client.post(reverse('users:logout'))
        resp_login = self.client.post(
            reverse('users:login'),
            {'username': 'test_client_new', 'password': 'StrongPass123!'},
            follow=True,
        )
        self.assertEqual(resp_login.status_code, 200)
        self.assertIn('Добро пожаловать', resp_login.content.decode('utf-8'))

    def test_cabinet_pages_require_auth_and_render_for_roles(self):
        cabinet_urls = [
            '/cabinet/',
            '/cabinet/materials/',
            '/cabinet/bookmarks/',
            '/cabinet/notifications/',
            '/cabinet/files/',
            '/cabinet/activity/',
        ]
        for url in cabinet_urls:
            self.assertEqual(self.client.get(url).status_code, 302, url)

        self.client.login(username='client_petrov', password='ClientPass123!')
        for url in cabinet_urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(
            self.client.get('/cabinet/article/create/').status_code,
            403,
        )

    def test_expert_article_create_edit_and_versioning(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.login(
                username='expert_volkov',
                password='ExpertPass123!',
            )
            cat = Category.objects.first()
            ind = Industry.objects.first()
            resp = self.client.post(
                reverse('users:cabinet_article_create'),
                {
                    'title': 'Регламент архивации таблиц',
                    'category': cat.pk,
                    'industry': ind.pk,
                    'summary': 'Порядок переноса старых данных.',
                    'content': 'Шаг 1. Проверка зависимостей.',
                    'status': Article.STATUS_PUBLISHED,
                    'access_level': Article.ACCESS_PUBLIC,
                    'change_note': 'Начальная версия',
                    'attachment_file': SimpleUploadedFile(
                        'archive.sql',
                        b'SELECT 1;',
                    ),
                },
                follow=True,
            )
            self.assertEqual(resp.status_code, 200)
            article = Article.objects.get(title='Регламент архивации таблиц')
            self.assertEqual(article.version_number, 1)
            self.assertTrue(
                Attachment.objects.filter(article=article).exists(),
            )

            self.client.post(
                reverse('users:cabinet_article_edit', args=[article.pk]),
                {
                    'title': 'Регламент архивации таблиц',
                    'category': cat.pk,
                    'industry': ind.pk,
                    'summary': 'Порядок переноса старых данных.',
                    'content': (
                        'Шаг 1. Проверка зависимостей.\nШаг 2. Выгрузка.'
                    ),
                    'status': Article.STATUS_PUBLISHED,
                    'access_level': Article.ACCESS_PUBLIC,
                    'change_note': 'Добавлен второй шаг',
                },
                follow=True,
            )
            article.refresh_from_db()
            self.assertEqual(article.version_number, 2)
