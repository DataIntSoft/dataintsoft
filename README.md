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
```

### Настройка окружения и PostgreSQL

1. Скопируйте шаблон переменных окружения и заполните параметры подключения к БД:
```bash
cp .env.example .env
```
2. Создайте базу данных `dataintsoft_km` в PostgreSQL (подробнее см. [database/README_DB.md](database/README_DB.md)).
3. Примените миграции и запустите сервер разработки:
```bash
python manage.py migrate
python manage.py seed_data
python manage.py check
python manage.py runserver
```

Альтернативно начальные данные можно загрузить из фикстуры:
```bash
python manage.py loaddata database/seed_data.json
```

## Тестовые учётные записи

| Логин | Пароль | Роль |
|---|---|---|
| `admin_neva` | `AdminPass123!` | Администратор |
| `expert_volkov` | `ExpertPass123!` | Эксперт / Разработчик |
| `employee_sokolova` | `StaffPass123!` | Сотрудник |
| `client_petrov` | `ClientPass123!` | Корпоративный клиент |

