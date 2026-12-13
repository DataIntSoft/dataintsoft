import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.models import AuditLog, FeedbackMessage


class PublicPagesAndFeedbackTests(TestCase):
    """Тесты публичных страниц и формы обратной связи."""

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

    def test_public_pages_accessible_with_breadcrumbs_and_footer(self):
        public_urls = [
            '/',
            '/about/',
            '/feedback/',
            '/knowledge/',
            '/knowledge/postgresql-index-optimization-retail/',
            '/categories/',
            '/industries/',
            '/products/',
            '/documents/',
            '/glossary/',
            '/faq/',
            '/search/',
        ]
        for url in public_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            html = response.content.decode('utf-8')
            self.assertIn('breadcrumbs-list', html, url)
            self.assertIn('Нева Александра Александровна', html, url)

    def test_feedback_submission_with_valid_and_invalid_file(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            bad_file = SimpleUploadedFile('script.exe', b'binary')
            resp_bad = self.client.post(
                reverse('core:feedback'),
                {
                    'sender_name': 'Тест Пользователь',
                    'sender_email': 'user@example.com',
                    'topic': FeedbackMessage.TOPIC_SUPPORT,
                    'subject': 'Проверка валидации',
                    'message': 'Тестовое сообщение',
                    'attachment': bad_file,
                },
            )
            self.assertEqual(resp_bad.status_code, 200)
            self.assertIn(
                'Недопустимый формат', resp_bad.content.decode('utf-8'),
            )

            ok_file = SimpleUploadedFile('notes.txt', b'sample content')
            resp_ok = self.client.post(
                reverse('core:feedback'),
                {
                    'sender_name': 'Иванов Пётр',
                    'sender_email': 'ivanov@example.com',
                    'company': 'ООО «Тест»',
                    'topic': FeedbackMessage.TOPIC_PRODUCT,
                    'subject': 'Вопрос по DIS DataHub',
                    'message': 'Прошу уточнить требования к PostgreSQL.',
                    'attachment': ok_file,
                },
                follow=True,
            )
            self.assertEqual(resp_ok.status_code, 200)
            self.assertIn(
                'успешно отправлено', resp_ok.content.decode('utf-8'),
            )
            self.assertTrue(
                FeedbackMessage.objects.filter(
                    subject='Вопрос по DIS DataHub',
                ).exists(),
            )
            self.assertTrue(
                AuditLog.objects.filter(
                    action='Отправлено обращение',
                ).exists(),
            )
