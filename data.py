from datetime import datetime, timedelta

from sqlalchemy import true, false

from models import StaticTask, db

STATIC_TASKS = [
            {
                'category': 'base',
                'title': 'Отель',
                'description': 'Забронировать отель на первые 3 ночи',
                'date_time': 100,
                'importance': 'medium'
            },
            {
                'category': 'base',
                'title': 'Загранпаспорт/Паспорт',
                'description': 'Проверить срок действия паспорта (и виз, если нужны). Рекомендуется, чтобы до окончания срока было не менее 6 месяцев на момент поездки.',
                'date_time': 100,
                'importance': 'high'
            },
            {
                'category': 'base',
                'title': 'Финансы',
                'description': 'Предупредить банк о поездке (страна, даты), чтобы не блокировали карты. Снять немного наличных в местной валюте.',
                'date_time': 80,
                'importance': 'high'
            },

            {
                'category': 'train',
                'title': 'Посадка',
                'description': 'Не забудьте распечатать или сохранить в оффлайн электронный билет на поезд',
                'date_time': 2,
                'importance': 'medium'
            },
            {
                'category': 'train',
                'title': 'Выбор мест',
                'description': 'Лучше заранее выбрать и купить места, чтобы сесть там, где вам будет наиболее комфортно.',
                'date_time': 100,
                'importance': 'medium'
            },
            {
                'category': 'train',
                'title': 'Еда в дорогу',
                'description': 'Приготовить или купить еду и напитки в вагон, учитывая длительность поездки.',
                'date_time': 10,
                'importance': 'low'
            },

            {
                'category': 'car',
                'title': 'Поездка будет долгой',
                'description': 'Проверьте, будут ли пробки и есть ли возможность поехать другим путем',
                'date_time': 2,
                'importance': 'medium'
            },
            {
                'category': 'car',
                'title': 'Техосмотр автомобиля',
                'description': 'Проверить уровень масла, давление в шинах, работу фар, стеклоомывателя и наличие аптечки/огнетушителя.',
                'date_time': 90,
                'importance': 'high'
            },
            {
                'category': 'car',
                'title': 'План парковок',
                'description': 'Изучить варианты парковки в пункте назначения (бронирование места, стоимость, безопасность).',
                'date_time': 70,
                'importance': 'medium'
            },

            {
                'category': 'bus',
                'title': 'Распечатать билеты',
                'description': 'Распечатать электронные билеты или сохранить их в офлайн-доступе на телефоне.',
                'date_time': 40,
                'importance': 'medium'
            },
            {
                'category': 'bus',
                'title': 'Уточнить место отправления',
                'description': 'Точно узнать адрес и номер автовокзала/платформы.',
                'date_time': 30,
                'importance': 'high'
            },

            {
                'category': 'plane',
                'title': 'Онлайн-регистрация',
                'description': 'Пройдите онлайн-регистрацию на рейс, чтобы выбрать удобные места и сэкономить время в аэропорту.',
                'date_time': 50,  # За 24-48 часов
                'importance': 'medium'
            },
            {
                'category': 'plane',
                'title': 'Ручная кладь',
                'description': 'Собрать в ручную кладь самое важное: документы, деньги, лекарства, гаджеты, зарядки',
                'date_time': 20,
                'importance': 'high'
            },

            {
                'category': 'alone',
                'title': 'Маршрут и бронирования',
                'description': 'Продумать ключевые точки маршрута и забронировать всё необходимое.',
                'date_time': 90,
                'importance': 'medium'
            },
            {
                'category': 'alone',
                'title': 'Уведомление близких',
                'description': 'Предупредить близких о поездке, если вы этого еще не сделали, чтобы они не волновались о вашем отстутсствии.',
                'date_time': 30,
                'importance': 'medium'
            },

            {
                'category': 'friends',
                'title': 'Совместный бюджет',
                'description': 'Создать общий счет (например, в банковском приложении) для общих трат (трансфер, жилье, продукты).',
                'date_time': 80,
                'importance': 'medium'
            },
            {
                'category': 'friends',
                'title': 'Распределение обязанностей',
                'description': 'Заранее распределить, кто за что отвечает (найти экскурсии, купить продукты, забронировать столик в ресторане).',
                'date_time': 70,
                'importance': 'low'
            },

            {
                'category': 'family',
                'title': 'Аптечка для ребенка',
                'description': 'Собрать детскую аптечку: жаропонижающее, средство от укачивания, пластыри, антисептики, привычные лекарства от аллергии/простуды.',
                'date_time': 90,
                'importance': 'high'
            },
            {
                'category': 'family',
                'title': 'Развлечения в дорогу',
                'description': 'Подготовить для детей книги, планшет с мультфильмами, наушники, раскраски, небольшие игрушки, чтобы занять их в пути.',
                'date_time': 30,
                'importance': 'medium'
            },

            {
                'category': 'partner',
                'title': 'Романтический сюрприз',
                'description': 'Забронировать столик в ресторане, заказать экскурсию для двоих или подготовить небольшой подарок.',
                'date_time': 60,
                'importance': 'low'
            },
            {
                'category': 'partner',
                'title': 'Обсуждение планов',
                'description': 'Согласовать ожидания от поездки: будет ли это активный отдых или релакс, список желаемых к посещению мест.',
                'date_time': 100,
                'importance': 'medium'
            },

            {
                'category': 'season',
                'title': 'Утепленная одежда',
                'description': 'Проверить и подготовить термобелье, зимнюю обувь, шапку, шарф, перчатки. Убедиться, что вещи в хорошем состоянии.',
                'date_time': 90,
                'importance': 'high'
            },
            {
                'category': 'season',
                'title': 'Авто в мороз',
                'description': 'Проверить аккумулятор и антифриз в автомобиле. Зарядить powerbank на случай разряда телефона на холоде.',
                'date_time': 80,
                'importance': 'medium'
            },

            {
                'category': 'season',
                'title': 'Обувь и зонт',
                'description': 'Взять непромокаемую обувь и компактный зонт или дождевик на случай дождя и слякоти.',
                'date_time': 50,
                'importance': 'medium'
            },
            {
                'category': 'season',
                'title': 'Аллергия',
                'description': 'Если страдаете от сезонной аллергии, положить в аптечку антигистаминные препараты.',
                'date_time': 70,
                'importance': 'low'
            },

            {
                'category': 'season',
                'title': 'Солнцезащитные средства',
                'description': 'Не забыть солнцезащитный крем (SPF 30+), солнцезащитные очки и головной убор (панама, кепка).',
                'date_time': 80,
                'importance': 'high'
            },
            {
                'category': 'season',
                'title': 'Защита от насекомых',
                'description': 'Приобрести репеллент от комаров и мошек, особенно при поездке на природу или в страны с жарким климатом.',
                'date_time': 60,
                'importance': 'medium'
            },

            {
                'category': 'season',
                'title': 'Ветровка/куртка',
                'description': 'Подготовить ветровку или непродуваемую куртку, так как погода осенью часто бывает ветреной и переменчивой.',
                'date_time': 60,
                'importance': 'medium'
            },
            {
                'category': 'season',
                'title': 'Аптечка от простуды',
                'description': 'Дополнить аптечку противопростудными средствами: thermometer, парацетамол/ибупрофен, леденцы от горла.',
                'date_time': 70,
                'importance': 'low'
            },

            {
                'category': 'items',
                'title': 'Адаптеры и связь',
                'description': 'Проверить тип розеток в стране назначения и купить переходник. Решить вопрос со связью (eSIM, роуминг, местная SIM-карта).',
                'date_time': 80,
                'importance': 'medium'
            },
            {
                'category': 'documents',
                'title': 'Медицинская страховка',
                'description': 'Оформить полис медицинского страхования для выезжающих за рубеж с учетом планируемой активности (например, спорт).',
                'date_time': 90,
                'importance': 'high'
            },
            {
                'category': 'documents',
                'title': 'Загранпаспорт',
                'description': 'Проверить срок действия загранпаспорта (обычно не менее 6 месяцев до конца поездки) и наличие билетов/других важных документов',
                'date_time': 45,
                'importance': 'high'
            },

            {
                'category': 'documents',
                'title': 'Внутренний паспорт',
                'description': 'Проверить наличие и состояние внутреннего паспорта гражданина РФ (актуально для поездок на поезде, заселения в отель).',
                'date_time': 100,
                'importance': 'high'
            },
            {
                'category': 'events',
                'title': 'Изучить локальные события',
                'description': 'Проверить, не проходят ли в пункте назначения фестивали, праздники или ремонты дорог, которые могут повлиять на маршрут.',
                'date_time': 50,
                'importance': 'low'
            }
        ]

def seed_database():
    """
    Инициализирует таблицу Task данными из STATIC_TASKS.
    Безопасна для повторного вызова — не создаёт дубликатов.
    """

    print("🔍 Проверка, нужно ли наполнять базу задачами...")

    # Если данные уже есть — не заполняем повторно
    existing = StaticTask.query.first()
    if existing:
        print("ℹ️ Seed уже выполнен ранее — пропускаем.")
        return

    print("🚀 Наполняем таблицу Task...")

    for item in STATIC_TASKS:
        task = StaticTask(
            category=str(item["category"]),   # true/false → "True"/"False"
            title=item["title"],
            description=item["description"],
            date_time=item["date_time"], # поменять, чтобы время из процентов искал
            importance=item["importance"]
        )

        db.session.add(task)

    db.session.commit()
    print("✅ Seed завершён! Все STATIC_TASKS добавлены.")