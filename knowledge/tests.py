import io
import shutil
import tempfile

from docx import Document
from openpyxl import load_workbook
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from knowledge.models import Attachment, Bookmark, Comment


class KnowledgeAccessAndExportTests(TestCase):
    """Тесты прав доступа к статьям, файлов и экспорта DOCX/XLSX."""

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

    def test_article_access_levels_by_role(self):
        client_slug = 'mdm-bank-client-deduplication'
        internal_slug = 'internal-incident-escalation-checklist'

        self.assertEqual(
            self.client.get(f'/knowledge/{client_slug}/').status_code,
            302,
        )
        self.assertEqual(
            self.client.get(f'/knowledge/{internal_slug}/').status_code,
            302,
        )

        self.client.login(username='client_petrov', password='ClientPass123!')
        self.assertEqual(
            self.client.get(f'/knowledge/{client_slug}/').status_code,
            200,
        )
        self.assertEqual(
            self.client.get(f'/knowledge/{internal_slug}/').status_code,
            403,
        )

        self.client.login(
            username='employee_sokolova',
            password='StaffPass123!',
        )
        self.assertEqual(
            self.client.get(f'/knowledge/{internal_slug}/').status_code,
            200,
        )

    def test_comments_bookmarks_and_document_upload(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.login(
                username='client_petrov',
                password='ClientPass123!',
            )
            slug = 'postgresql-index-optimization-retail'

            self.client.post(
                reverse('knowledge:add_comment', args=[slug]),
                {'text': 'Хорошая статья для практики'},
            )
            comment = Comment.objects.get(
                text='Хорошая статья для практики',
            )

            self.client.post(
                reverse('knowledge:toggle_bookmark', args=[slug]),
            )
            self.assertTrue(
                Bookmark.objects.filter(
                    user__username='client_petrov',
                    article__slug=slug,
                ).exists(),
            )

            self.client.post(
                reverse('knowledge:document_upload'),
                {
                    'title': 'Тестовая инструкция',
                    'file': SimpleUploadedFile('guide.txt', b'guide body'),
                    'is_public': 'on',
                },
            )
            att = Attachment.objects.get(title='Тестовая инструкция')
            dl_resp = self.client.get(
                reverse('knowledge:document_download', args=[att.pk]),
            )
            self.assertEqual(dl_resp.status_code, 200)
            list(dl_resp.streaming_content)
            dl_resp.close()
            att.refresh_from_db()
            self.assertEqual(att.downloads_count, 1)

            self.client.login(
                username='employee_sokolova',
                password='StaffPass123!',
            )
            self.assertEqual(
                self.client.post(
                    reverse('knowledge:delete_comment', args=[comment.pk]),
                ).status_code,
                403,
            )

    def test_docx_and_xlsx_exports(self):
        slug = 'postgresql-index-optimization-retail'
        docx_resp = self.client.get(
            reverse('knowledge:article_export_docx', args=[slug]),
        )
        self.assertEqual(docx_resp.status_code, 200)
        doc = Document(io.BytesIO(docx_resp.content))
        full_text = '\n'.join(p.text for p in doc.paragraphs)
        self.assertIn('Оптимизация индексов PostgreSQL', full_text)

        self.client.login(username='client_petrov', password='ClientPass123!')
        self.assertEqual(
            self.client.get(
                reverse('knowledge:articles_export_xlsx'),
            ).status_code,
            403,
        )
        prod_xlsx = self.client.get(reverse('knowledge:products_export_xlsx'))
        self.assertEqual(prod_xlsx.status_code, 200)
        wb_prod = load_workbook(io.BytesIO(prod_xlsx.content))
        self.assertGreaterEqual(wb_prod.active.max_row, 2)

        self.client.login(username='expert_volkov', password='ExpertPass123!')
        art_xlsx = self.client.get(reverse('knowledge:articles_export_xlsx'))
        self.assertEqual(art_xlsx.status_code, 200)
        wb_art = load_workbook(io.BytesIO(art_xlsx.content))
        self.assertGreaterEqual(wb_art.active.max_row, 2)
