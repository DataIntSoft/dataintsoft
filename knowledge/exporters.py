from io import BytesIO

from django.http import HttpResponse
from docx import Document
from docx.shared import Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def export_article_to_docx(article):
    """Формирует документ Word (.docx) с паспортом и текстом статьи."""
    doc = Document()

    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)

    company_p = doc.add_paragraph()
    company_run = company_p.add_run(
        'ООО «Дата Интегрейшн Софтвер» — Сервис управления знаниями',
    )
    company_run.bold = True
    company_run.font.size = Pt(10)
    company_run.font.color.rgb = RGBColor(30, 58, 95)

    heading = doc.add_heading(article.title, level=1)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(30, 58, 95)

    subtitle = doc.add_paragraph(
        f'Паспорт материала базы знаний (версия v{article.version_number})',
    )
    subtitle.runs[0].italic = True

    doc.add_heading('Метаданные материала', level=2)
    tags_text = ', '.join(t.name for t in article.tags.all()) or '—'
    meta_rows = [
        ('Категория', article.category.name),
        ('Отрасль', article.industry.name if article.industry else '—'),
        (
            'Программный продукт',
            str(article.product) if article.product else '—',
        ),
        ('Автор', article.author.get_display_name()),
        ('Уровень доступа', article.get_access_level_display()),
        ('Статус', article.get_status_display()),
        ('Теги', tags_text),
        ('Создано', article.created_at.strftime('%d.%m.%Y %H:%M')),
        ('Обновлено', article.updated_at.strftime('%d.%m.%Y %H:%M')),
        ('Просмотров', str(article.views_count)),
    ]

    table = doc.add_table(rows=len(meta_rows), cols=2)
    table.style = 'Table Grid'
    for idx, (label, value) in enumerate(meta_rows):
        row_cells = table.rows[idx].cells
        row_cells[0].text = label
        row_cells[1].text = value
        if row_cells[0].paragraphs and row_cells[0].paragraphs[0].runs:
            row_cells[0].paragraphs[0].runs[0].bold = True

    doc.add_heading('Краткое описание', level=2)
    doc.add_paragraph(article.summary)

    doc.add_heading('Содержание', level=2)
    for block in article.content.splitlines():
        if block.strip():
            doc.add_paragraph(block)

    attachments = list(article.attachments.all())
    if attachments:
        doc.add_heading('Прикреплённые файлы', level=2)
        for att in attachments:
            size_label = att.get_readable_size()
            doc.add_paragraph(
                f'{att.title} ({att.file_ext.upper()}, {size_label})',
                style='List Bullet',
            )

    versions = list(article.versions.select_related('edited_by').all())
    if versions:
        doc.add_heading('История версий', level=2)
        ver_table = doc.add_table(rows=len(versions) + 1, cols=4)
        ver_table.style = 'Table Grid'
        headers = ['Версия', 'Дата', 'Редактор', 'Комментарий']
        for col_idx, header_text in enumerate(headers):
            cell = ver_table.rows[0].cells[col_idx]
            cell.text = header_text
            if cell.paragraphs and cell.paragraphs[0].runs:
                cell.paragraphs[0].runs[0].bold = True
        for row_idx, ver in enumerate(versions, start=1):
            cells = ver_table.rows[row_idx].cells
            cells[0].text = f'v{ver.version_number}'
            cells[1].text = ver.created_at.strftime('%d.%m.%Y %H:%M')
            cells[2].text = (
                ver.edited_by.get_display_name() if ver.edited_by else '—'
            )
            cells[3].text = ver.change_note or 'Обновление материала'

    footer_p = doc.add_paragraph()
    footer_run = footer_p.add_run(
        'Документ сформирован автоматически в системе '
        'DataIntSoft Knowledge Hub.',
    )
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(107, 114, 128)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


def _build_styled_workbook(sheet_title, headers, rows):
    """Создаёт оформленную книгу Excel с автошириной и автофильтром."""
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    header_fill = PatternFill(
        start_color='1E3A5F',
        end_color='1E3A5F',
        fill_type='solid',
    )
    header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    cell_font = Font(name='Calibri', size=10)
    thin_side = Side(style='thin', color='CBD5E1')
    border = Border(
        left=thin_side,
        right=thin_side,
        top=thin_side,
        bottom=thin_side,
    )

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(
            horizontal='center',
            vertical='center',
            wrap_text=True,
        )
    ws.row_dimensions[1].height = 24

    for row_data in rows:
        ws.append(row_data)
        row_num = ws.max_row
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_num, column=col_idx)
            cell.font = cell_font
            cell.border = border
            cell.alignment = Alignment(vertical='top', wrap_text=True)

    for col_idx in range(1, len(headers) + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(str(headers[col_idx - 1]))
        for row_num in range(2, ws.max_row + 1):
            val = ws.cell(row=row_num, column=col_idx).value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)

    ws.freeze_panes = 'A2'
    if ws.max_row >= 1:
        last_col = get_column_letter(len(headers))
        ws.auto_filter.ref = f'A1:{last_col}{ws.max_row}'

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def export_articles_to_xlsx(articles):
    """Формирует реестр статей базы знаний в формате XLSX."""
    headers = [
        'ID',
        'Заголовок',
        'Категория',
        'Отрасль',
        'Программный продукт',
        'Автор',
        'Статус',
        'Уровень доступа',
        'Версия',
        'Просмотры',
        'Обновлено',
    ]
    rows = []
    for art in articles:
        rows.append(
            [
                art.id,
                art.title,
                art.category.name,
                art.industry.name if art.industry else '—',
                art.product.name if art.product else '—',
                art.author.get_display_name(),
                art.get_status_display(),
                art.get_access_level_display(),
                f'v{art.version_number}',
                art.views_count,
                art.updated_at.strftime('%d.%m.%Y %H:%M'),
            ],
        )
    return _build_styled_workbook('Реестр статей', headers, rows)


def export_products_to_xlsx(products):
    """Формирует матрицу программных продуктов по отраслям в формате XLSX."""
    headers = [
        'Название',
        'Происхождение',
        'Разработчик / вендор',
        'Версия',
        'Статус',
        'Отрасли применения',
        'Статей в базе',
        'Краткое описание',
    ]
    rows = []
    for prod in products:
        industries_text = (
            ', '.join(i.name for i in prod.industries.all()) or '—'
        )
        rows.append(
            [
                prod.name,
                prod.get_product_type_display(),
                prod.vendor,
                f'v{prod.version}',
                prod.get_status_display(),
                industries_text,
                getattr(prod, 'articles_count', prod.articles.count()),
                prod.short_description,
            ],
        )
    return _build_styled_workbook('Программные продукты', headers, rows)


def export_users_to_xlsx(users):
    """Формирует отчёт по пользователям и ролям в формате XLSX."""
    headers = [
        'ID',
        'Логин',
        'ФИО',
        'E-mail',
        'Роль',
        'Отдел / организация',
        'Должность',
        'Статус',
        'Дата регистрации',
    ]
    rows = []
    for user in users:
        rows.append(
            [
                user.id,
                user.username,
                user.get_display_name(),
                user.email or '—',
                user.get_role_display(),
                user.department or '—',
                user.position or '—',
                'Активен' if user.is_active else 'Заблокирован',
                user.date_joined.strftime('%d.%m.%Y'),
            ],
        )
    return _build_styled_workbook('Пользователи', headers, rows)


def _build_file_response(buffer, content_type, filename):
    """Формирует HTTP-ответ для скачивания бинарного файла."""
    response = HttpResponse(buffer.getvalue(), content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def build_docx_response(buffer, filename):
    """Возвращает HTTP-ответ с документом Word (.docx)."""
    return _build_file_response(
        buffer,
        (
            'application/vnd.openxmlformats-officedocument.'
            'wordprocessingml.document'
        ),
        filename,
    )


def build_xlsx_response(buffer, filename):
    """Возвращает HTTP-ответ с таблицей Excel (.xlsx)."""
    return _build_file_response(
        buffer,
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        filename,
    )
