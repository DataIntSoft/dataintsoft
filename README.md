# DataIntSoft Knowledge Hub

Информационный сервис управления знаниями в коммерческой организации (ООО «Дата Интегрейшн Софтвер»).

Проект разрабатывается в рамках выпускной квалификационной работы (автор: Нева Александра Александровна).

## Стек технологий (базовый)
- Python 3.10.5
- Django 5.1.4
- PostgreSQL (`psycopg2-binary 2.9.13`)
- `python-dotenv 1.0.1`
- `python-docx 1.2.0`, `openpyxl 3.1.5`

## Первоначальная установка и запуск

```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

