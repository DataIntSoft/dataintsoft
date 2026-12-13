from io import BytesIO

from docx import Document
from docx.shared import Pt, RGBColor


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
            doc.add_paragraph(
                f'{att.title} ({att.file_ext.upper()}, {att.get_readable_size()})',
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
        'Документ сформирован автоматически в системе DataIntSoft Knowledge Hub.',
    )
    footer_run.font.size = Pt(9)
    footer_run.font.color.rgb = RGBColor(107, 114, 128)

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
