from datetime import timedelta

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
                    'товарных остатков и кассовых чеков содержат десятки '
                    'миллионов строк. При росте ассортимента и количества '
                    'торговых точек стандартные одиночные индексы перестают '
                    'обеспечивать приемлемое время отклика на витринах.\n\n'
                    'Для ускорения типовых запросов рекомендуется строить '
                    'составные B-Tree индексы с учётом порядка селективности '
                    'и условий фильтрации, например по связке колонок '
                    '(store_id, sku_id, updated_at). Это позволяет '
                    'планировщику отсекать лишние блоки страниц уже на этапе '
                    'индексного сканирования.\n\n'
                    'Для активных товарных позиций целесообразно применять '
                    'частичные индексы с условием WHERE is_active = true. '
                    'Такой индекс занимает в несколько раз меньше места в '
                    'оперативной памяти, быстрее обновляется при ночной '
                    'переоценке и снижает нагрузку на дисковую подсистему.\n\n'
                    'Перед переводом изменений в промышленную эксплуатацию '
                    'следует регулярно анализировать планы запросов через '
                    'EXPLAIN (ANALYZE, BUFFERS) и контролировать '
                    'своевременную работу autovacuum, чтобы статистика '
                    'распределения ключей оставалась актуальной.'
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
                    'Платформа DIS DataHub Core проектируется как '
                    'многослойный интеграционный контур, разделяющий поток '
                    'обработки на три независимых уровня: Staging, Core и '
                    'Data Marts. Подобная изоляция упрощает диагностику '
                    'ошибок и повторную обработку партий данных.\n\n'
                    'На уровне Staging поступающие пакеты из банковских и '
                    'учётных систем фиксируются в исходном виде с '
                    'техническими метками времени и идентификатором батча. '
                    'При сбое источника повторный запуск не требует '
                    'повторного обращения к внешней системе.\n\n'
                    'На этапе перехода в слой Core выполняются проверки '
                    'типов, нормализация кодов справочников и дедупликация '
                    'записей по бизнес-ключам. Изменения фиксируются с '
                    'поддержкой историчности медленно меняющихся измерений '
                    'по схеме SCD Type 2.\n\n'
                    'Завершающий слой Data Marts формирует агрегированные '
                    'витрины для аналитических отчётов и BI-систем. '
                    'Оркестратор автоматически строит граф зависимостей и '
                    'уведомляет дежурного инженера о задержках регламентного '
                    'окна загрузки.'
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
                    'При объединении АБС, карточного процессинга и CRM-систем '
                    'в банке неизбежно возникают дублирующиеся анкеты одного '
                    'и того же клиента. Расхождения в написании адреса, '
                    'смена паспорта или опечатки операциониста приводят к '
                    'искажению отчётности и повторным коммуникациям.\n\n'
                    'Регламент MDM-контура начинается с предварительной '
                    'стандартизации полей: приведения ФИО к единому регистру, '
                    'очистки телефонных номеров от лишних символов и '
                    'валидации контрольных цифр ИНН и СНИЛС.\n\n'
                    'Далее записи сравниваются по набору весовых правил '
                    'нечёткого поиска. Если итоговый коэффициент совпадения '
                    'превышает порог 0.92, система автоматически объединяет '
                    'профили и формирует эталонную «золотую запись» с '
                    'сохранением ссылок на источники.\n\n'
                    'Спорные пары с коэффициентом в диапазоне от 0.75 до 0.92 '
                    'направляются в очередь ручной верификации специалистом '
                    'сопровождения данных. Все решения по слиянию '
                    'протоколируются в журнале истории изменений для '
                    'возможности отката.'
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
                    'Таблицы финансовых проводок и расчётных документов '
                    'ежедневно пополняются миллионами записей, при этом '
                    'основная доля аналитических запросов обращается к '
                    'данным за текущий месяц или закрытый квартал. Хранение '
                    'всего массива в одной монолитной таблице замедляет '
                    'построение индексов и усложняет регламентное '
                    'обслуживание.\n\n'
                    'Для таких таблиц в корпоративном хранилище применяется '
                    'декларативное партиционирование RANGE по дате '
                    'операции с месячным или недельным интервалом. Каждая '
                    'секция имеет собственные компактные индексы и может '
                    'размещаться на отдельном табличном пространстве.\n\n'
                    'Во время выполнения аналитических запросов за конкретный '
                    'отчётный период планировщик задействует механизм '
                    'partition pruning и сканирует только нужные секции. Это '
                    'красноречиво сокращает объём дискового чтения и '
                    'ускоряет расчёт агрегатов.\n\n'
                    'По истечении срока оперативного хранения устаревшие '
                    'партиции безопасно отсоединяются командой DETACH '
                    'PARTITION без длительной блокировки текущей работы '
                    'витрин и переносятся в архивное хранилище.'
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
                    'Медицинские информационные системы содержат сведения '
                    'особых категорий персональных данных, защита которых '
                    'строго регламентируется законодательством 152-ФЗ. '
                    'Передача необработанных резервных копий на стенды '
                    'разработки и тестирования несёт критические риски.\n\n'
                    'Перед выгрузкой реестров в тестовую или аналитическую '
                    'среду все идентифицирующие атрибуты пациента должны '
                    'проходить детерминированное маскирование по утверждённой '
                    'карте полей. Настройка выполняется до выгрузки за '
                    'пределы защищённого контура.\n\n'
                    'Модуль DIS MedRegistry Bridge заменяет ФИО, серию и '
                    'номер полиса ОМС, адрес проживания и телефонные номера '
                    'на криптографически стойкие псевдонимы. При этом '
                    'полностью сохраняется ссылочная целостность между '
                    'таблицами приёмов, лабораторных исследований и '
                    'назначений.\n\n'
                    'Аналитики и разработчики получают статистически '
                    'достоверную выборку для проверки производительности '
                    'SQL-запросов и построения отчётности без доступа к '
                    'реальным данным пациентов.'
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
                    'Для обеспечения отказоустойчивости критичных банковских '
                    'и торговых сервисов базовым стандартом выступает '
                    'кластер из одного ведущего узла и двух резервных '
                    'реплик, размещённых в разных стойках или зонах '
                    'доступности.\n\n'
                    'На этапе первоначальной конфигурации задаются параметры '
                    'wal_level = replica, ограничивается max_wal_senders и '
                    'создаются физические слоты репликации. Использование '
                    'слотов исключает удаление сегментов журнала WAL до их '
                    'получения отстающей репликой.\n\n'
                    'Для балансировки нагрузки одна из реплик переводится в '
                    'синхронный режим (synchronous_commit = on) для защиты от '
                    'потери подтверждённых транзакций, а вторая остаётся '
                    'асинхронной и обслуживает тяжёлые аналитические '
                    'выборки на чтение.\n\n'
                    'Дежурные администраторы контролируют отставание по '
                    'байтам через представление pg_stat_replication и '
                    'регулярно проводят учебные тренировки автоматического '
                    'переключения ведущей роли через Patroni.'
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
                    'При поступлении критического оповещения от подсистемы '
                    'DIS QualityGuard дежурный инженер сопровождения обязан в '
                    'течение 15 минут зафиксировать инцидент в трекере и '
                    'проверить журнал этапов ночной ETL-загрузки.\n\n'
                    'На первом этапе диагностики определяется причина сбоя: '
                    'недоступность источника, изменение структуры входного '
                    'файла или превышение допустимого порога пустых значений '
                    'в ключевых колонках.\n\n'
                    'Если проблема вызвана нарушением регламента на стороне '
                    'системы-поставщика, аналитик приостанавливает публикацию '
                    'витрины и направляет уведомление ответственному '
                    'представителю заказчика с приложением протокола '
                    'расхождений.\n\n'
                    'После получения исправленного пакета выполняется '
                    'повторный прогон проблемного батча в изолированном окне '
                    'и контрольная сверка сумм по витринам, а инцидент '
                    'закрывается с описанием мер предотвращения.'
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
                    'В территориально распределённых торговых сетях с сотнями '
                    'магазинов нередко возникают кратковременные обрывы '
                    'связи между локальными кассовыми серверами и '
                    'центральным ЦОД. Прямая запись в центральную базу в '
                    'таких условиях приводит к потерям чеков.\n\n'
                    'Типовой конвейер на базе Apache NiFi принимает '
                    'JSON-события по защищённому каналу HTTPS, проверяет '
                    'схему документа и помещает неподтверждённые сообщения '
                    'в локальную персистентную очередь с повтором.\n\n'
                    'Перед отправкой в хранилище процессоры выполняют '
                    'пакетное сжатие и объединение мелких событий в блоки, '
                    'что существенно снижает число транзакций в единицу '
                    'времени и экономит пропускную способность каналов.\n\n'
                    'На стороне приёмного контура выполняется идемпотентная '
                    'запись по уникальному ключу чека, поэтому даже при '
                    'повторной доставке пакета исключается появление '
                    'дублей в витрине продаж.'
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
            {
                'slug': 'retail-loyalty-data-mart-design',
                'title': (
                    'Проектирование витрин программ лояльности '
                    'для торговых сетей'
                ),
                'summary': (
                    'Модель «звезда» для расчёта начислений бонусов, '
                    'сегментации покупателей и оценки акций в ретейле.'
                ),
                'content': (
                    'Аналитика программ лояльности требует объединения '
                    'позиций кассовых чеков, списаний бонусных баллов и '
                    'демографического профиля держателя карты. При прямых '
                    'запросах к транзакционной базе расчёт отчётов по '
                    'промоакциям занимает десятки минут.\n\n'
                    'Для ускорения аналитики строится витрина данных по '
                    'схеме «звезда»: центральная таблица фактов покупок и '
                    'бонусных операций связывается с измерениями магазинов, '
                    'товарной матрицы, календарного периода и сегментов '
                    'клиентов.\n\n'
                    'В массивно-параллельной СУБД Arenadata DB ключом '
                    'распределения таблицы фактов выбирается идентификатор '
                    'клиента. Это гарантирует локальное выполнение '
                    'соединений (colocated join) при подсчёте частоты '
                    'визитов и среднего чека.\n\n'
                    'Обновление витрины настраивается в инкрементальном '
                    'режиме каждые два часа, что позволяет маркетологам '
                    'оперативно оценивать отклик аудитории и корректировать '
                    'параметры действующих акций.'
                ),
                'category': categories['dwh'],
                'industry': industries['retail'],
                'product': products['arenadata-db'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 58,
                'tags': ['dwh', 'sql', 'highload'],
            },
            {
                'slug': 'banking-audit-trail-postgresql',
                'title': (
                    'Неизменяемый журнал аудита банковских операций '
                    'в PostgreSQL'
                ),
                'summary': (
                    'Подходы к защите истории действий пользователей и '
                    'критичных таблиц от несанкционированного изменения.'
                ),
                'content': (
                    'Банковские и финансовые организации обязаны обеспечивать '
                    'полную прослеживаемость операций со справочниками, '
                    'лимитами и клиентскими счетами. Журнал аудита должен '
                    'быть защищён даже от случайного редактирования '
                    'учётными записями сопровождения.\n\n'
                    'В PostgreSQL для этого выделяется отдельная схема '
                    'audit с жёстким разграничением привилегий: рабочая '
                    'роль приложения получает право только на INSERT через '
                    'триггерную функцию с атрибутом SECURITY DEFINER, тогда '
                    'как права UPDATE и DELETE полностью отзываются.\n\n'
                    'В строку аудита сохраняются время события в UTC, имя '
                    'инициатора, IP-адрес сессии, тип операции и снимки '
                    'значений до и после изменения в компактном формате '
                    'JSONB.\n\n'
                    'Для долгосрочного хранения старые месячные партиции '
                    'журнала сжимаются, подписываются контрольной суммой и '
                    'выгружаются в защищённый архив службы информационной '
                    'безопасности.'
                ),
                'category': categories['dbms-postgresql'],
                'industry': industries['banking'],
                'product': products['postgres-pro-enterprise'],
                'author': users[User.ROLE_ADMIN],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 83,
                'tags': ['postgresql', 'sql', '152-fz'],
            },
            {
                'slug': 'finance-regulatory-reconciliation-etl',
                'title': (
                    'Сверка данных расчётных систем перед сдачей '
                    'финансовой отчётности'
                ),
                'summary': (
                    'Методика автоматического контроля сходимости остатков и '
                    'оборотов в интеграционных процессах финансовой сферы.'
                ),
                'content': (
                    'В период закрытия финансового периода данные в витрины '
                    'поступают из нескольких учётных систем: главной книги, '
                    'казначейства и платёжных шлюзов. Малейшее расхождение '
                    'между источником и хранилищем недопустимо при '
                    'подготовке регуляторной отчётности.\n\n'
                    'В конвейер DIS DataHub Core встраивается обязательный '
                    'шаг кросс-системной сверки: после завершения загрузки '
                    'пакета вычисляются контрольные суммы дебетовых и '
                    'кредитовых оборотов в разрезе балансовых счетов и '
                    'валют.\n\n'
                    'Полученные агрегаты автоматически сопоставляются с '
                    'контрольными витринами систем-источников. При '
                    'обнаружении расхождений хотя бы на одну копейку '
                    'формируется реестр проблемных проводок с точным '
                    'указанием идентификатора документа.\n\n'
                    'Витрина отчётности переводится в статус подтверждённой '
                    'только после прохождения всех контрольных правил, а '
                    'итоговый протокол сверки экспортируется в формат Excel '
                    'для финансового контролёра.'
                ),
                'category': categories['data-integration-etl'],
                'industry': industries['finance'],
                'product': products['dis-datahub-core'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 64,
                'tags': ['etl', 'dwh', 'sql'],
            },
            {
                'slug': 'medicine-nsi-reference-synchronization',
                'title': (
                    'Синхронизация медицинских справочников НСИ между МИС '
                    'и хранилищем'
                ),
                'summary': (
                    'Порядок обновления классификаторов МКБ-10, номенклатуры '
                    'услуг и лекарственных препаратов в медицинских базах.'
                ),
                'content': (
                    'Разрозненные медицинские информационные системы в сети '
                    'клиник нередко используют локальные версии '
                    'классификаторов диагнозов и медицинских услуг. Это '
                    'затрудняет сведение общей статистики заболеваемости и '
                    'формирование единых счетов.\n\n'
                    'Для решения задачи развёртывается централизованный узел '
                    'нормативно-справочной информации на базе DIS MedRegistry '
                    'Bridge. Эталонные справочники МКБ-10 и федеральные '
                    'классификаторы загружаются по расписанию и проходят '
                    'проверку версионности.\n\n'
                    'При изменении справочника система рассылает обновления '
                    'в подключённые клиники через версионированные таблицы '
                    'сопоставления, сохраняя исторические коды для '
                    'закрытых случаев лечения.\n\n'
                    'В результате врачи продолжают работать в привычных '
                    'интерфейсах МИС, а центральное хранилище получает '
                    'сопоставимые и корректно классифицированные показатели '
                    'по всем филиалам.'
                ),
                'category': categories['mdm-data-quality'],
                'industry': industries['medicine'],
                'product': products['dis-medregistry-bridge'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 51,
                'tags': ['mdm', '152-fz'],
            },
            {
                'slug': 'dis-qualityguard-dq-rules-catalog',
                'title': (
                    'Библиотека типовых правил контроля качества данных '
                    'в DIS QualityGuard'
                ),
                'summary': (
                    'Обзор проверок полноты, уникальности, форматов и '
                    'ссылочной целостности при приёме данных.'
                ),
                'content': (
                    'На практике свыше 80% инцидентов в аналитической '
                    'отчётности связаны с типовыми ошибками на входе: '
                    'пустыми обязательными полями, нарушением форматов дат и '
                    '«осиротевшими» внешними ключами.\n\n'
                    'DIS QualityGuard поставляется с библиотекой готовых '
                    'декларативных правил, разделённых на четыре класса: '
                    'полнота (NOT NULL), уникальность бизнес-ключей, '
                    'соответствие регулярным выражениям и ссылочная '
                    'целостность между витринами.\n\n'
                    'Для каждого правила администратор настраивает уровень '
                    'критичности. Информационные предупреждения лишь '
                    'фиксируются в журнале профилирования, а блокирующие '
                    'ошибки останавливают публикацию неконсистентного '
                    'пакета.\n\n'
                    'Заказчики и аналитики отслеживают динамику индекса '
                    'качества данных по каждому источнику и выгружают '
                    'детализацию выявленных аномалий для передачи команде '
                    'сопровождения.'
                ),
                'category': categories['own-solutions'],
                'industry': industries['cross-industry'],
                'product': products['dis-qualityguard'],
                'author': users[User.ROLE_EXPERT],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_CLIENT,
                'is_featured': False,
                'views_count': 71,
                'tags': ['mdm', 'etl', 'sql'],
            },
            {
                'slug': 'postgres-backup-pitr-recovery-runbook',
                'title': (
                    'Регламент резервного копирования и восстановления '
                    'PostgreSQL на момент времени'
                ),
                'summary': (
                    'Порядок настройки архивирования WAL и проверки '
                    'резервных копий методом Point-in-Time Recovery (PITR).'
                ),
                'content': (
                    'Логические дампы pg_dump подходят для небольших баз '
                    'разработки, но на промышленных хранилищах размером в '
                    'сотни гигабайт они не позволяют быстро восстановить '
                    'систему с минимальной потерей транзакций.\n\n'
                    'Корпоративный регламент предписывает комбинировать '
                    'ежедневные физические базовые копии с непрерывным '
                    'архивированием сегментов журнала упреждающей записи '
                    'WAL на выделенное сетевое хранилище.\n\n'
                    'При ошибочном массовом удалении данных администратор '
                    'разворачивает базовую копию на резервном сервере и '
                    'указывает целевое время восстановления '
                    'recovery_target_time за секунду до ошибочной '
                    'транзакции.\n\n'
                    'Не реже одного раза в месяц выполняется обязательное '
                    'тестовое восстановление из архива на изолированный '
                    'стенд с проверкой контрольных сумм и запуском тестовых '
                    'запросов.'
                ),
                'category': categories['dbms-postgresql'],
                'industry': industries['cross-industry'],
                'product': products['postgres-pro-enterprise'],
                'author': users[User.ROLE_ADMIN],
                'status': Article.STATUS_PUBLISHED,
                'access_level': Article.ACCESS_PUBLIC,
                'is_featured': False,
                'views_count': 104,
                'tags': ['postgresql', 'replication'],
            },
        ]

        day_offsets = [0, 2, 2, 4, 5, 5, 7, 10, 10, 12, 15, 19, 23, 28]
        result = []
        for idx, item in enumerate(items):
            tag_slugs = item.pop('tags')
            defaults = dict(item)
            days_ago = day_offsets[idx] if idx < len(day_offsets) else idx * 2
            article_dt = now - timedelta(days=days_ago, hours=(idx * 3) % 10)
            if defaults['status'] == Article.STATUS_PUBLISHED:
                defaults['published_at'] = article_dt
            article, created = Article.objects.get_or_create(
                slug=item['slug'],
                defaults=defaults,
            )
            if created:
                article.tags.set([tags[s] for s in tag_slugs])
                Article.objects.filter(pk=article.pk).update(
                    created_at=article_dt,
                    updated_at=article_dt,
                    published_at=defaults.get('published_at'),
                )
                ver = ArticleVersion.objects.create(
                    article=article,
                    version_number=1,
                    title=article.title,
                    content=article.content,
                    change_note='Первоначальная публикация материала',
                    edited_by=article.author,
                )
                ArticleVersion.objects.filter(pk=ver.pk).update(
                    created_at=article_dt,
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
