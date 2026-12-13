from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import AuditLog, FeedbackMessage, Notification
from knowledge.models import (
    Article,
    ArticleVersion,
    Attachment,
    Bookmark,
    Category,
    Comment,
    FAQItem,
    GlossaryTerm,
    Industry,
    SoftwareProduct,
    Tag,
)
from users.models import User


class Command(BaseCommand):
    """Заполнение базы данных начальными справочниками и тестовыми записями."""

    help = 'Наполняет базу данных тестовыми данными DataIntSoft'

    def handle(self, *args, **options):
        users = self._create_users()
        industries = self._create_industries()
        categories = self._create_categories()
        tags = self._create_tags()
        products = self._create_products(industries)
        articles = self._create_articles(
            users,
            industries,
            categories,
            products,
            tags,
        )
        self._create_glossary(categories)
        self._create_faq()
        self._create_core_records(users, articles)
        self.stdout.write(
            self.style.SUCCESS('Начальные данные успешно загружены.')
        )

    def _create_users(self):
        data = [
            {
                'username': 'admin_neva',
                'password': 'AdminPass123!',
                'email': 'neva@dataintsoft.local',
                'first_name': 'Александра',
                'last_name': 'Нева',
                'role': User.ROLE_ADMIN,
                'department': 'Администрация платформы',
                'position': 'Администратор базы знаний',
                'phone': '+7 (495) 100-10-01',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'expert_volkov',
                'password': 'ExpertPass123!',
                'email': 'volkov@dataintsoft.local',
                'first_name': 'Дмитрий',
                'last_name': 'Волков',
                'role': User.ROLE_EXPERT,
                'department': 'Отдел собственной разработки',
                'position': 'Ведущий архитектор БД',
                'phone': '+7 (495) 100-10-02',
                'is_staff': False,
                'is_superuser': False,
            },
            {
                'username': 'employee_sokolova',
                'password': 'StaffPass123!',
                'email': 'sokolova@dataintsoft.local',
                'first_name': 'Елена',
                'last_name': 'Соколова',
                'role': User.ROLE_EMPLOYEE,
                'department': 'Отдел внедрения',
                'position': 'Системный аналитик',
                'phone': '+7 (495) 100-10-03',
                'is_staff': False,
                'is_superuser': False,
            },
            {
                'username': 'client_petrov',
                'password': 'ClientPass123!',
                'email': 'petrov@client-bank.local',
                'first_name': 'Алексей',
                'last_name': 'Петров',
                'role': User.ROLE_CLIENT,
                'department': 'ПАО «ФинТраст Банк»',
                'position': 'Руководитель ИТ-сопровождения',
                'phone': '+7 (495) 200-20-10',
                'is_staff': False,
                'is_superuser': False,
            },
        ]

        result = {}
        for item in data:
            password = item.pop('password')
            user, created = User.objects.get_or_create(
                username=item['username'],
                defaults=item,
            )
            if created:
                user.set_password(password)
                user.save()
            result[item['role']] = user
        return result

    def _create_industries(self):
        items = [
            (
                'retail',
                'Ретейл',
                'Системы учёта товарных остатков, кассовые витрины и '
                'аналитика потребительского спроса.',
                1,
            ),
            (
                'banking',
                'Банки',
                'Высоконагруженные хранилища транзакций, клиентские профили '
                'и витрины отчётности для банков.',
                2,
            ),
            (
                'finance',
                'Финансы',
                'Интеграция расчётных платформ, аудит операций и контроль '
                'целостности финансовых регистров.',
                3,
            ),
            (
                'medicine',
                'Медицина',
                'Медицинские информационные базы, защита персональных данных '
                'пациентов и обмен реестрами.',
                4,
            ),
            (
                'cross-industry',
                'Кросс-отраслевые решения',
                'Общие методики администрирования PostgreSQL, резервного '
                'копирования и контроля качества данных.',
                5,
            ),
        ]

        result = {}
        for slug, name, desc, order in items:
            obj, _ = Industry.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'description': desc,
                    'sort_order': order,
                },
            )
            result[slug] = obj
        return result

    def _create_categories(self):
        items = [
            (
                'dbms-postgresql',
                'СУБД и PostgreSQL',
                'Архитектура, индексирование, репликация и настройка '
                'производительности PostgreSQL.',
                1,
            ),
            (
                'data-integration-etl',
                'Интеграция данных и ETL',
                'Проектирование конвейеров загрузки и трансформации данных '
                'между учётными системами.',
                2,
            ),
            (
                'dwh',
                'Хранилища данных (DWH)',
                'Моделирование витрин данных, партиционирование и регламенты '
                'построения отчётности.',
                3,
            ),
            (
                'mdm-data-quality',
                'Качество и мастер-данные (MDM)',
                'Правила валидации, дедупликация контрагентов и эталонные '
                'справочники.',
                4,
            ),
            (
                'own-solutions',
                'Собственные решения DataIntSoft',
                'Документация и руководства по продуктам отдела собственной '
                'разработки.',
                5,
            ),
            (
                'partner-software',
                'Партнёрское ПО',
                (
                    'Инструкции по внедрению и сопровождению программных '
                    'продуктов партнёров компании.'
                ),
                6,
            ),
        ]

        result = {}
        for slug, name, desc, order in items:
            obj, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'description': desc,
                    'sort_order': order,
                },
            )
            result[slug] = obj
        return result

    def _create_tags(self):
        items = [
            ('postgresql', 'PostgreSQL'),
            ('sql', 'SQL'),
            ('etl', 'ETL'),
            ('mdm', 'MDM'),
            ('highload', 'HighLoad'),
            ('replication', 'Репликация'),
            ('152-fz', '152-ФЗ'),
            ('dwh', 'DWH'),
        ]
        result = {}
        for slug, name in items:
            obj, _ = Tag.objects.get_or_create(
                slug=slug,
                defaults={'name': name},
            )
            result[slug] = obj
        return result

    def _create_products(self, industries):
        items = [
            {
                'slug': 'dis-datahub-core',
                'name': 'DIS DataHub Core',
                'product_type': SoftwareProduct.TYPE_OWN,
                'vendor': 'ООО «Дата Интегрейшн Софтвер»',
                'version': '2.4',
                'status': SoftwareProduct.STATUS_ACTIVE,
                'short_description': (
                    'Платформа оркестрации потоков данных и синхронизации '
                    'справочников между корпоративными БД.'
                ),
                'description': (
                    'Собственная разработка ООО «Дата Интегрейшн Софтвер» '
                    'для пакетного и потокового обмена данными между ERP, '
                    'CRM и аналитическими хранилищами на базе PostgreSQL.'
                ),
                'industries': ['retail', 'banking', 'finance'],
            },
            {
                'slug': 'dis-qualityguard',
                'name': 'DIS QualityGuard',
                'product_type': SoftwareProduct.TYPE_OWN,
                'vendor': 'ООО «Дата Интегрейшн Софтвер»',
                'version': '1.8',
                'status': SoftwareProduct.STATUS_ACTIVE,
                'short_description': (
                    'Модуль автоматического профилирования и проверки '
                    'качества табличных данных.'
                ),
                'description': (
                    'Инструмент контроля полноты, уникальности и ссылочной '
                    'целостности данных с формированием реестра инцидентов.'
                ),
                'industries': ['banking', 'finance', 'medicine'],
            },
            {
                'slug': 'dis-medregistry-bridge',
                'name': 'DIS MedRegistry Bridge',
                'product_type': SoftwareProduct.TYPE_OWN,
                'vendor': 'ООО «Дата Интегрейшн Софтвер»',
                'version': '1.2',
                'status': SoftwareProduct.STATUS_PILOT,
                'short_description': (
                    'Шлюз обмена деперсонализированными медицинскими '
                    'реестрами и справочниками.'
                ),
                'description': (
                    'Специализированное решение для медицинских организаций, '
                    'обеспечивающее валидацию и передачу данных с учётом '
                    'требований 152-ФЗ.'
                ),
                'industries': ['medicine'],
            },
            {
                'slug': 'postgres-pro-enterprise',
                'name': 'Postgres Pro Enterprise',
                'product_type': SoftwareProduct.TYPE_PARTNER,
                'vendor': 'Postgres Professional',
                'version': '16.2',
                'status': SoftwareProduct.STATUS_ACTIVE,
                'short_description': (
                    'Корпоративная СУБД для высоконагруженных транзакционных '
                    'и аналитических систем.'
                ),
                'description': (
                    'Партнёрское решение, внедряемое специалистами компании '
                    'в банках и крупных торговых сетях с настройкой '
                    'отказоустойчивых кластеров.'
                ),
                'industries': ['banking', 'retail', 'finance'],
            },
            {
                'slug': 'arenadata-db',
                'name': 'Arenadata DB',
                'product_type': SoftwareProduct.TYPE_PARTNER,
                'vendor': 'Группа Arenadata',
                'version': '6.25',
                'status': SoftwareProduct.STATUS_ACTIVE,
                'short_description': (
                    'Массивно-параллельная СУБД для корпоративных хранилищ '
                    'данных и аналитики больших объёмов.'
                ),
                'description': (
                    'Используется для построения витрин данных в ретейле и '
                    'финансовом секторе с поддержкой распределённых запросов.'
                ),
                'industries': ['retail', 'finance'],
            },
            {
                'slug': 'apache-nifi-flow',
                'name': 'Apache NiFi Enterprise Flow',
                'product_type': SoftwareProduct.TYPE_PARTNER,
                'vendor': 'Apache / Партнёрская сборка',
                'version': '1.24',
                'status': SoftwareProduct.STATUS_ACTIVE,
                'short_description': (
                    'Система маршрутизации, преобразования и доставки потоков '
                    'событий.'
                ),
                'description': (
                    'Применяется для сбора телеметрии кассового оборудования, '
                    'банковских логов и событий интеграционных шин.'
                ),
                'industries': ['retail', 'banking', 'cross-industry'],
            },
        ]

        result = {}
        for item in items:
            ind_slugs = item.pop('industries')
            obj, created = SoftwareProduct.objects.get_or_create(
                slug=item['slug'],
                defaults=item,
            )
            if created:
                obj.industries.set([industries[s] for s in ind_slugs])
            result[item['slug']] = obj
        return result

    def _create_articles(
        self,
        users,
        industries,
        categories,
        products,
        tags,
    ):
        now = timezone.now()
        items = [
            {
                'slug': 'postgresql-index-optimization-retail',
                'title': (
                    'Оптимизация индексов PostgreSQL для товарных витрин '
                    'в ретейле'
                ),
                'summary': (
                    'Практические приёмы ускорения поиска по остаткам и '
                    'истории чеков с помощью составных и частичных индексов.'
                ),
                'content': (
                    'В высоконагруженных системах розничной торговли таблицы '
                    'остатков и чеков содержат десятки миллионов строк.\n\n'
                    '1. Используйте составные B-Tree индексы с учётом порядка '
                    'селективности колонок (store_id, sku_id, updated_at).\n'
                    '2. Для активных позиций применяйте частичные индексы '
                    'WHERE is_active = true, что уменьшает размер индекса и '
                    'ускоряет обновление.\n'
                    '3. Регулярно анализируйте планы запросов через EXPLAIN '
                    '(ANALYZE, BUFFERS) и следите за статистикой autovacuum.'
                ),
                'category': categories['dbms-postgresql'],
                'industry': industries['retail'],
                'product': products['postgres-pro-enterprise'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': True,
                'views_count': 148,
                'tags': ['postgresql', 'sql', 'highload'],
            },
            {
                'slug': 'dis-datahub-core-etl-architecture',
                'title': (
                    'Архитектура конвейеров загрузки данных в DIS DataHub Core'
                ),
                'summary': (
                    'Описание этапов извлечения, валидации и инкрементальной '
                    'загрузки данных в хранилище.'
                ),
                'content': (
                    'Платформа DIS DataHub Core разделяет поток обработки на '
                    'три независимых слоя: Staging, Core и Data Marts.\n\n'
                    'На уровне Staging данные фиксируются в исходном виде с '
                    'техническими метками времени. Далее применяются правила '
                    'проверки типов и дедупликации, после чего записи '
                    'попадают в нормализованное ядро хранилища.'
                ),
                'category': categories['own-solutions'],
                'industry': industries['banking'],
                'product': products['dis-datahub-core'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': True,
                'views_count': 112,
                'tags': ['etl', 'dwh', 'postgresql'],
            },
            {
                'slug': 'mdm-bank-client-deduplication',
                'title': (
                    'Дедупликация клиентских записей в банковском MDM-контуре'
                ),
                'summary': (
                    'Методика сопоставления профилей физических лиц и '
                    'формирования золотой записи клиента.'
                ),
                'content': (
                    'При объединении нескольких банковских систем возникает '
                    'проблема дублирования карточек клиентов.\n\n'
                    'Регламент предусматривает нормализацию ФИО, телефонов и '
                    'документов, расчёт весовых коэффициентов совпадения и '
                    'автоматическое слияние при превышении порога 0.92. '
                    'Пограничные случаи передаются на проверку оператору.'
                ),
                'category': categories['mdm-data-quality'],
                'industry': industries['banking'],
                'product': products['dis-qualityguard'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_CLIENT,
                'is_featured': False,
                'views_count': 89,
                'tags': ['mdm', 'sql'],
            },
            {
                'slug': 'dwh-partitioning-finance-transactions',
                'title': (
                    'Партиционирование финансовых транзакций по периодам в DWH'
                ),
                'summary': (
                    'Схема декларативного разбиения таблиц по месяцам для '
                    'ускорения квартальной отчётности.'
                ),
                'content': (
                    'Для таблиц финансовых проводок целесообразно '
                    'применять декларативное партиционирование RANGE по '
                    'дате операции.\n\n'
                    'Это позволяет отключать устаревшие секции без '
                    'блокировки рабочих таблиц и сокращает время '
                    'выполнения агрегатных запросов за отчётный период '
                    'за счёт partition pruning.'
                ),
                'category': categories['dwh'],
                'industry': industries['finance'],
                'product': products['arenadata-db'],
                'author': users[User.ROLE_ADMIN],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': True,
                'views_count': 96,
                'tags': ['dwh', 'postgresql', 'highload'],
            },
            {
                'slug': 'medicine-152fz-personal-data-masking',
                'title': (
                    'Маскирование медицинских данных согласно '
                    'требованиям 152-ФЗ'
                ),
                'summary': (
                    'Рекомендации по обезличиванию персональных данных '
                    'пациентов при передаче в тестовые и аналитические среды.'
                ),
                'content': (
                    'Перед выгрузкой медицинских реестров в среду '
                    'разработки или аналитическую витрину все персональные '
                    'идентификаторы должны проходить детерминированное '
                    'маскирование.\n\n'
                    'DIS MedRegistry Bridge заменяет ФИО, номер полиса и '
                    'контактные данные на псевдонимы с сохранением ссылочной '
                    'целостности между таблицами приёмов и назначений.'
                ),
                'category': categories['own-solutions'],
                'industry': industries['medicine'],
                'product': products['dis-medregistry-bridge'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 74,
                'tags': ['152-fz', 'mdm'],
            },
            {
                'slug': 'streaming-replication-failover-guide',
                'title': (
                    'Настройка потоковой репликации и переключения '
                    'узлов PostgreSQL'
                ),
                'summary': (
                    'Пошаговая инструкция по конфигурации синхронной и '
                    'асинхронной репликации для критичных сервисов.'
                ),
                'content': (
                    'Для обеспечения непрерывности банковских и финансовых '
                    'сервисов применяется кластер из ведущего узла и двух '
                    'реплик.\n\n'
                    'В статье описаны параметры wal_level, max_wal_senders, '
                    'настройка слотов репликации и проверка отставания реплик '
                    'через представление pg_stat_replication.'
                ),
                'category': categories['dbms-postgresql'],
                'industry': industries['cross-industry'],
                'product': products['postgres-pro-enterprise'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 131,
                'tags': ['postgresql', 'replication', 'highload'],
            },
            {
                'slug': 'internal-incident-escalation-checklist',
                'title': (
                    'Внутренний регламент эскалации инцидентов '
                    'качества данных'
                ),
                'summary': (
                    'Служебная инструкция для сотрудников отдела внедрения '
                    'при сбоях ночных ETL-загрузок.'
                ),
                'content': (
                    'При получении оповещения от DIS QualityGuard дежурный '
                    'аналитик проверяет журнал этапов загрузки, фиксирует '
                    'проблемный источник и при необходимости запускает '
                    'повторную обработку батча после согласования '
                    'с заказчиком.'
                ),
                'category': categories['data-integration-etl'],
                'industry': industries['cross-industry'],
                'product': products['dis-qualityguard'],
                'author': users[User.ROLE_EMPLOYEE],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_INTERNAL,
                'is_featured': False,
                'views_count': 42,
                'tags': ['etl', 'mdm'],
            },
            {
                'slug': 'apache-nifi-retail-pos-collector',
                'title': (
                    'Сбор данных с кассовых узлов ретейла через Apache NiFi'
                ),
                'summary': (
                    'Шаблон настройки процессоров приёма и буферизации '
                    'событий продаж в распределённой сети магазинов.'
                ),
                'content': (
                    'В распределённой сети магазинов возможны кратковременные '
                    'обрывы связи. Конвейер Apache NiFi накапливает очереди '
                    'сообщений и гарантирует доставку без дублирования в '
                    'центральную базу данных после восстановления канала.'
                ),
                'category': categories['partner-software'],
                'industry': industries['retail'],
                'product': products['apache-nifi-flow'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_CLIENT,
                'is_featured': False,
                'views_count': 67,
                'tags': ['etl', 'highload'],
            },
        ]

        result = []
        for item in items:
            tag_slugs = item.pop('tags')
            defaults = dict(item)
            if defaults['status'] == Article.STATUS_PUBLISHED:
                defaults['published_at'] = now
            article, created = Article.objects.get_or_create(
                slug=item['slug'],
                defaults=defaults,
            )
            if created:
                article.tags.set([tags[s] for s in tag_slugs])
                ArticleVersion.objects.create(
                    article=article,
                    version_number=1,
                    title=article.title,
                    content=article.content,
                    change_note='Первоначальная публикация материала',
                    edited_by=article.author,
                )
            result.append(article)
        return result

    def _create_glossary(self, categories):
        items = [
            (
                'subd',
                'Система управления базами данных',
                'СУБД',
                'Программный комплекс для создания, хранения, обновления и '
                'поиска структурированных данных.',
                'dbms-postgresql',
            ),
            (
                'etl',
                'Извлечение, преобразование и загрузка',
                'ETL',
                'Процесс переноса данных из источников в хранилище с '
                'предварительной очисткой и приведением к единой схеме.',
                'data-integration-etl',
            ),
            (
                'dwh',
                'Корпоративное хранилище данных',
                'DWH',
                'Предметно-ориентированная и интегрированная база данных, '
                'предназначенная для аналитики и управленческой отчётности.',
                'dwh',
            ),
            (
                'mdm',
                'Управление мастер-данными',
                'MDM',
                'Набор процессов и инструментов для поддержания единых '
                'эталонных справочников клиентов, товаров и контрагентов.',
                'mdm-data-quality',
            ),
            (
                'oltp',
                'Оперативная обработка транзакций',
                'OLTP',
                'Режим работы баз данных с большим числом коротких '
                'транзакций в реальном времени.',
                'dbms-postgresql',
            ),
            (
                'olap',
                'Аналитическая обработка данных',
                'OLAP',
                'Технология быстрого выполнения сложных агрегатных и '
                'многомерных запросов по историческим данным.',
                'dwh',
            ),
            (
                'replication',
                'Репликация базы данных',
                '',
                'Механизм непрерывного копирования изменений с основного '
                'сервера БД на резервные узлы для отказоустойчивости.',
                'dbms-postgresql',
            ),
            (
                'partitioning',
                'Партиционирование таблиц',
                '',
                'Разделение крупной логической таблицы на физические секции '
                'по диапазону дат или ключу для ускорения запросов.',
                'dbms-postgresql',
            ),
        ]

        for slug, term, abbr, definition, cat_slug in items:
            GlossaryTerm.objects.get_or_create(
                slug=slug,
                defaults={
                    'term': term,
                    'abbreviation': abbr,
                    'definition': definition,
                    'category': categories[cat_slug],
                },
            )

    def _create_faq(self):
        items = [
            (
                'Как получить доступ к закрытым материалам для '
                'корпоративных клиентов?',
                'Пройдите регистрацию и обратитесь через форму обратной '
                'связи с указанием названия организации — администратор '
                'подтвердит роль корпоративного клиента.',
                'Доступ и роли',
                1,
            ),
            (
                'Какие форматы файлов можно загружать в базу знаний?',
                'Поддерживаются документы PDF, DOCX, XLSX, TXT, CSV, SQL, '
                'изображения PNG/JPG и архивы ZIP размером до 10 МБ.',
                'Работа с файлами',
                2,
            ),
            (
                'Можно ли выгрузить статью или реестр продуктов '
                'в Word или Excel?',
                'Да, на странице статьи доступна выгрузка паспорта материала '
                'в формате .docx, а из табличных списков и админ-панели '
                'выполняется экспорт в .xlsx.',
                'Экспорт документов',
                3,
            ),
            (
                'Чем отличаются собственные решения DataIntSoft '
                'от партнёрского ПО?',
                'Собственные решения разрабатываются внутренним отделом '
                'компании (например, DIS DataHub Core), а партнёрское ПО '
                '(Postgres Pro, Arenadata DB) поставляется и адаптируется '
                'под инфраструктуру заказчика.',
                'Продукты компании',
                4,
            ),
            (
                'Как предложить новую статью или доработку регламента?',
                'Сотрудники и клиенты могут отправить запрос через личный '
                'кабинет или форму обратной связи, а эксперты публикуют '
                'материалы напрямую через редактор.',
                'Работа со статьями',
                5,
            ),
        ]

        for question, answer, topic, order in items:
            FAQItem.objects.get_or_create(
                question=question,
                defaults={
                    'answer': answer,
                    'topic': topic,
                    'sort_order': order,
                    'is_published': True,
                },
            )

    def _create_core_records(self, users, articles):
        if articles:
            sample_docs = [
                (
                    'Чек-лист индексов PostgreSQL для ретейла',
                    'postgres_retail_indexes.sql',
                    articles[0],
                    users[User.ROLE_EXPERT],
                    '-- Пример частичного индекса для активных остатков\n'
                    'CREATE INDEX CONCURRENTLY idx_stock_active_sku\n'
                    'ON retail_stock (store_id, sku_id)\n'
                    'WHERE is_active = true;\n',
                ),
                (
                    'Спецификация слоёв ETL в DIS DataHub Core',
                    'dis_datahub_etl_spec.txt',
                    articles[1],
                    users[User.ROLE_EXPERT],
                    'Слой 1: Staging (сырые данные с меткой загрузки).\n'
                    'Слой 2: Core (нормализованные таблицы и дедупликация).\n'
                    'Слой 3: Data Marts (отраслевые витрины отчётности).\n',
                ),
                (
                    'Шаблон правил проверки качества данных',
                    'quality_rules_template.csv',
                    None,
                    users[User.ROLE_ADMIN],
                    'rule_code;entity;check_type;severity\n'
                    'DQ_001;client_profile;not_null_inn;high\n'
                    'DQ_002;retail_receipt;positive_total;medium\n',
                ),
            ]
            for title, filename, article_obj, owner, content in sample_docs:
                if not Attachment.objects.filter(title=title).exists():
                    att = Attachment(
                        title=title,
                        article=article_obj,
                        uploaded_by=owner,
                        is_public=True,
                    )
                    att.file.save(
                        filename,
                        ContentFile(content.encode('utf-8')),
                        save=True,
                    )

            Comment.objects.get_or_create(
                article=articles[0],
                author=users[User.ROLE_EMPLOYEE],
                defaults={
                    'text': (
                        'Проверили частичные индексы на проекте торговой '
                        'сети — время отклика сократилось в 3 раза.'
                    ),
                },
            )
            Bookmark.objects.get_or_create(
                user=users[User.ROLE_CLIENT],
                article=articles[1],
            )
            Bookmark.objects.get_or_create(
                user=users[User.ROLE_EMPLOYEE],
                article=articles[0],
            )

        FeedbackMessage.objects.get_or_create(
            subject='Запрос документации по настройке DIS QualityGuard',
            defaults={
                'user': users[User.ROLE_CLIENT],
                'sender_name': 'Петров Алексей Викторович',
                'sender_email': 'petrov@client-bank.local',
                'company': 'ПАО «ФинТраст Банк»',
                'topic': FeedbackMessage.TOPIC_PRODUCT,
                'message': (
                    'Просим направить актуальный шаблон правил проверки '
                    'дублей для банковских счетов.'
                ),
                'status': FeedbackMessage.STATUS_NEW,
            },
        )

        Notification.objects.get_or_create(
            recipient=users[User.ROLE_CLIENT],
            title='Добро пожаловать в сервис управления знаниями',
            defaults={
                'sender': users[User.ROLE_ADMIN],
                'message': (
                    'Ваша учётная запись активирована с правами '
                    'корпоративного клиента.'
                ),
                'level': Notification.LEVEL_INFO,
                'link': '/knowledge/',
            },
        )

        AuditLog.objects.get_or_create(
            action='Начальное наполнение БД',
            object_type='System',
            object_repr='seed_data',
            defaults={
                'user': users[User.ROLE_ADMIN],
                'details': (
                    'Созданы базовые пользователи, справочники и статьи.'
                ),
            },
        )
