# База данных PostgreSQL

Проект **DataIntSoft Knowledge Hub** использует СУБД **PostgreSQL**.

## Создание базы данных

```sql
CREATE DATABASE dataintsoft_km
    WITH ENCODING 'UTF8'
    LC_COLLATE = 'ru_RU.UTF-8'
    LC_CTYPE = 'ru_RU.UTF-8';
```

На Windows при необходимости можно указать стандартную локаль (`C` или `Russian_Russia.1251` с шаблоном `template0`):

```sql
CREATE DATABASE dataintsoft_km
    WITH ENCODING 'UTF8'
    TEMPLATE template0;
```

## Применение миграций

```bash
python manage.py migrate
```

Актуальная SQL-схема (`schema.sql`) и тестовые данные (`seed_data.json`) будут размещаться в этой директории по мере разработки моделей.
