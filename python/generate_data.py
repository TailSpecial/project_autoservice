# ============================================================
# Семестровый проект: Автосервис (project_autoservice)
# Файл: python/generate_data.py
# Назначение: генерация воспроизводимых данных в формате CSV
# ============================================================

import csv
import os
import random
from datetime import date, timedelta

# Фиксированный seed для воспроизводимости результатов
random.seed(42)

# Папка для сохранения CSV-файлов
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)


# ============================================================
# Вспомогательные функции
# ============================================================

def transliterate(text):
    """Простая транслитерация русского текста в латиницу."""
    table = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
        'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
        'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
        'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
        'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya'
    }
    return ''.join(table.get(c.lower(), c) for c in text)


def random_date(start_year=2026, start_month=1, end_month=10):
    """
    Случайная дата в формате ISO: YYYY-MM-DD.
    Формат ISO корректно сортируется как строка, поддерживается
    функциями SQLite (strftime) и напрямую совместим с типом DATE в PostgreSQL.
    """
    start = date(start_year, start_month, 1)
    end = date(start_year, end_month, 28)
    delta = (end - start).days
    d = start + timedelta(days=random.randint(0, delta))
    return d.strftime("%Y-%m-%d")


# ============================================================
# 1. Генерация клиентов (25 записей)
# ============================================================

def generate_clients(n=25):
    male_names = [
        "Иван", "Алексей", "Сергей", "Дмитрий", "Андрей",
        "Максим", "Николай", "Артём", "Владимир", "Роман", "Евгений", "Павел"
    ]
    female_names = [
        "Анна", "Елена", "Ольга", "Мария", "Татьяна",
        "Наталья", "Ирина", "Светлана", "Екатерина", "Юлия"
    ]
    male_surnames = [
        "Иванов", "Петров", "Сидоров", "Кузнецов", "Смирнов",
        "Попов", "Васильев", "Соколов", "Михайлов", "Новиков", "Фёдоров", "Морозов"
    ]
    female_surnames = [
        "Иванова", "Петрова", "Сидорова", "Кузнецова", "Смирнова",
        "Попова", "Васильева", "Соколова", "Михайлова", "Новикова", "Фёдорова", "Морозова"
    ]

    clients = []
    used_names = set()
    used_phones = set()

    # Первым клиентом гарантированно добавляем "Иванов Иван" для демонстрации поиска
    clients.append({
        "name": "Иванов Иван",
        "phone": "+7-916-100-01-01",
        "email": "ivanov.ivan@mail.ru",
        "registered_at": "2026-01-12"
    })
    used_names.add(("Иванов", "Иван"))
    used_phones.add("+7-916-100-01-01")

    while len(clients) < n:
        is_male = random.choice([True, True, False])
        first = random.choice(male_names if is_male else female_names)
        last = random.choice(male_surnames if is_male else female_surnames)
        if (last, first) in used_names:
            continue
        used_names.add((last, first))

        while True:
            phone = (
                f"+7-9{random.randint(10, 99)}-"
                f"{random.randint(100, 999)}-"
                f"{random.randint(10, 99)}-"
                f"{random.randint(10, 99)}"
            )
            if phone not in used_phones:
                used_phones.add(phone)
                break

        # Примерно у 15% клиентов email отсутствует (NULL в БД)
        if len(clients) % 7 == 0:
            email = ""
        else:
            domain = random.choice(["mail.ru", "yandex.ru", "gmail.com"])
            email = f"{transliterate(last)}.{transliterate(first)}@{domain}"

        clients.append({
            "name": f"{last} {first}",
            "phone": phone,
            "email": email,
            "registered_at": random_date(2026, 1, 9)
        })

    return clients


# ============================================================
# 2. Генерация мастеров (8 записей, фиксированный штат)
# ============================================================

def generate_masters():
    return [
        {"name": "Волков Олег",       "specialization": "engine",      "experience_years": 12, "hourly_rate": 2500.0, "hired_at": "2018-03-15"},
        {"name": "Зайцев Игорь",      "specialization": "engine",      "experience_years": 7,  "hourly_rate": 2100.0, "hired_at": "2021-06-01"},
        {"name": "Лебедев Виктор",    "specialization": "chassis",     "experience_years": 9,  "hourly_rate": 1900.0, "hired_at": "2019-09-10"},
        {"name": "Козлов Антон",      "specialization": "chassis",     "experience_years": 4,  "hourly_rate": 1600.0, "hired_at": "2023-02-20"},
        {"name": "Орлов Денис",       "specialization": "electrics",   "experience_years": 10, "hourly_rate": 2400.0, "hired_at": "2020-04-05"},
        {"name": "Титов Кирилл",      "specialization": "electrics",   "experience_years": 5,  "hourly_rate": 1850.0, "hired_at": "2022-11-12"},
        {"name": "Громов Станислав",  "specialization": "body",        "experience_years": 8,  "hourly_rate": 2200.0, "hired_at": "2020-08-18"},
        {"name": "Белов Александр",   "specialization": "diagnostics", "experience_years": 6,  "hourly_rate": 2000.0, "hired_at": "2022-01-10"},
    ]


# ============================================================
# 3. Генерация автомобилей (32 записи)
# Клиенты 23..25 оставлены без машин для демонстрации LEFT JOIN + IS NULL
# ============================================================

def generate_cars(n_clients=25, n_cars=32):
    catalog = [
        ("Toyota", "Camry"), ("Toyota", "RAV4"), ("Toyota", "Corolla"),
        ("Kia", "Rio"), ("Kia", "Sportage"), ("Kia", "Ceed"),
        ("Hyundai", "Solaris"), ("Hyundai", "Creta"), ("Hyundai", "Tucson"),
        ("Lada", "Vesta"), ("Lada", "Granta"),
        ("Volkswagen", "Polo"), ("Volkswagen", "Tiguan"),
        ("Skoda", "Octavia"), ("Skoda", "Rapid"),
        ("Ford", "Focus"), ("Nissan", "Qashqai"), ("Renault", "Duster"),
        ("BMW", "X3"), ("Mazda", "CX-5")
    ]
    plate_letters = "АВЕКМНОРСТУХ"
    vin_chars = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
    regions = ["77", "99", "50", "78", "16", "66"]

    cars = []
    used_vins = set()
    used_plates = set()

    # Первые 22 клиента получают хотя бы по одному авто; клиенты 23..25 — без авто
    active_client_ids = list(range(1, n_clients - 2))

    for idx in range(n_cars):
        if idx < len(active_client_ids):
            client_id = active_client_ids[idx]
        else:
            client_id = random.choice(active_client_ids)

        brand, model = random.choice(catalog)
        year = random.randint(2013, 2025)
        age = 2026 - year
        mileage = random.randint(max(5000, age * 9000), age * 22000 + 10000)

        while True:
            vin = "XW8" + "".join(random.choices(vin_chars, k=14))
            if vin not in used_vins:
                used_vins.add(vin)
                break

        while True:
            l1 = random.choice(plate_letters)
            nums = f"{random.randint(100, 999)}"
            l2 = random.choice(plate_letters)
            l3 = random.choice(plate_letters)
            reg = random.choice(regions)
            plate = f"{l1}{nums}{l2}{l3}{reg}"
            if plate not in used_plates:
                used_plates.add(plate)
                break

        cars.append({
            "client_id": client_id,
            "brand": brand,
            "model": model,
            "year": year,
            "vin": vin,
            "license_plate": plate,
            "mileage": mileage
        })

    return cars


# ============================================================
# 4. Генерация склада запчастей (15 записей)
# ============================================================

def generate_parts():
    return [
        {"title": "Масло моторное синтетическое 5W-40 (4 л)", "article": "PRT-001", "category": "fluids",     "price": 3400.0,  "stock_qty": 45},
        {"title": "Фильтр масляный двигателя",                "article": "PRT-002", "category": "filters",    "price": 650.0,   "stock_qty": 60},
        {"title": "Фильтр воздушный двигателя",               "article": "PRT-003", "category": "filters",    "price": 950.0,   "stock_qty": 40},
        {"title": "Фильтр салонный угольный",                 "article": "PRT-004", "category": "filters",    "price": 850.0,   "stock_qty": 38},
        {"title": "Колодки тормозные передние (комплект)",    "article": "PRT-005", "category": "brakes",     "price": 3200.0,  "stock_qty": 28},
        {"title": "Диск тормозной передний вентилируемый",    "article": "PRT-006", "category": "brakes",     "price": 4800.0,  "stock_qty": 16},
        {"title": "Тормозная жидкость DOT-4 (1 л)",           "article": "PRT-007", "category": "fluids",     "price": 750.0,   "stock_qty": 35},
        {"title": "Амортизатор передний газомасляный",        "article": "PRT-008", "category": "suspension", "price": 5600.0,  "stock_qty": 14},
        {"title": "Стойка стабилизатора передняя",            "article": "PRT-009", "category": "suspension", "price": 1450.0,  "stock_qty": 26},
        {"title": "Ремень ГРМ с роликами (комплект)",         "article": "PRT-010", "category": "engine",     "price": 9200.0,  "stock_qty": 10},
        {"title": "Свеча зажигания иридиевая",                "article": "PRT-011", "category": "engine",     "price": 1150.0,  "stock_qty": 48},
        {"title": "Аккумулятор 60 Ач обратная полярность",    "article": "PRT-012", "category": "electrics",  "price": 7900.0,  "stock_qty": 9},
        {"title": "Лампа головного света H7 LED",             "article": "PRT-013", "category": "electrics",  "price": 1800.0,  "stock_qty": 22},
        {"title": "Генератор в сборе 120A",                   "article": "PRT-014", "category": "electrics",  "price": 14500.0, "stock_qty": 4},
        {"title": "Антифриз G12+ красный (5 л)",              "article": "PRT-015", "category": "fluids",     "price": 1950.0,  "stock_qty": 20},
    ]


# ============================================================
# 5. Генерация заказ-нарядов / работ (55 записей)
# Автомобили 30..32 оставлены без работ для демонстрации NOT EXISTS
# ============================================================

def generate_works(masters, n_cars=32, n_works=55):
    works_by_spec = {
        "engine": [
            ("Плановая замена моторного масла и фильтров", 1.0, 2000.0),
            ("Замена комплекта ГРМ", 4.5, 11000.0),
            ("Замена свечей зажигания", 1.0, 2200.0),
            ("Капитальный ремонт ГБЦ", 8.0, 19500.0),
            ("Промывка топливных форсунок", 1.5, 3500.0),
        ],
        "chassis": [
            ("Замена передних тормозных колодок", 1.0, 1800.0),
            ("Замена передних тормозных дисков и колодок", 2.0, 3800.0),
            ("Замена передних амортизаторов", 2.5, 4800.0),
            ("Замена стоек стабилизатора", 1.0, 1700.0),
            ("Регулировка сход-развала 3D", 1.0, 2400.0),
        ],
        "electrics": [
            ("Замена аккумулятора и проверка зарядки", 0.5, 1200.0),
            ("Замена ламп головного света и регулировка фар", 1.0, 1900.0),
            ("Ремонт электропроводки датчика ABS", 2.0, 4600.0),
            ("Установка и настройка сигнализации", 3.5, 8200.0),
        ],
        "body": [
            ("Локальная покраска переднего бампера", 4.0, 9500.0),
            ("Полировка кузова и защитное покрытие", 3.0, 6800.0),
            ("Устранение вмятины крыла без покраски", 2.0, 4500.0),
        ],
        "diagnostics": [
            ("Компьютерная диагностика двигателя и ЭБУ", 1.0, 2000.0),
            ("Комплексная диагностика перед покупкой", 1.5, 3200.0),
            ("Диагностика ходовой части на подъёмнике", 0.5, 1100.0),
        ],
    }

    statuses = ["completed", "in_progress", "new", "cancelled"]
    weights = [0.58, 0.18, 0.14, 0.10]
    notes_pool = [
        "Рекомендована повторная проверка через 10 000 км",
        "Клиент запросил оригинальные комплектующие",
        "Выполнено в день обращения",
        "Проведена контрольная поездка после ремонта",
        "", "", ""  # часть примечаний NULL
    ]

    serviced_car_ids = list(range(1, n_cars - 2))  # 1..29
    works = []

    for i in range(n_works):
        car_id = serviced_car_ids[i % len(serviced_car_ids)] if i < len(serviced_car_ids) else random.choice(serviced_car_ids)
        master_idx = random.randint(0, len(masters) - 1)
        master_id = master_idx + 1
        spec = masters[master_idx]["specialization"]

        title, duration, base_cost = random.choice(works_by_spec[spec])
        # Небольшая вариация стоимости ±10%
        labor_cost = round(base_cost * random.choice([0.95, 1.0, 1.05, 1.1]), 2)
        status = random.choices(statuses, weights=weights)[0]
        # Гарантируем, что первая работа имеет статус in_progress для демонстрации транзакции 2
        if i == 0:
            status = "in_progress"

        works.append({
            "car_id": car_id,
            "master_id": master_id,
            "title": title,
            "work_date": random_date(2026, 1, 10),
            "status": status,
            "labor_cost": labor_cost,
            "duration_hours": duration,
            "notes": random.choice(notes_pool)
        })

    return works


# ============================================================
# 6. Генерация использованных запчастей (M:N, ~90 записей)
# Запчасти 14 и 15 не используются (для запроса NOT IN),
# работы 49..55 выполняются без запчастей (для запроса EXCEPT).
# ============================================================

def generate_work_parts(works, parts):
    work_parts = []
    used_pairs = set()

    # Маппинг ключевых слов названия работы -> рекомендуемые part_id (1..13)
    keyword_parts = [
        ("масла", [1, 2, 3]),
        ("ГРМ", [10]),
        ("свечей", [11]),
        ("колодок", [5, 7]),
        ("дисков", [5, 6, 7]),
        ("амортизатор", [8, 9]),
        ("стабилизатор", [9]),
        ("аккумулятор", [12]),
        ("ламп", [13]),
    ]

    for work_id in range(1, min(len(works) - 6, len(works)) + 1):
        w = works[work_id - 1]
        matched = []
        for kw, pids in keyword_parts:
            if kw.lower() in w["title"].lower():
                matched.extend(pids)

        if not matched:
            # Для остальных работ выбираем 1–2 случайные расходные запчасти из 1..13
            matched = random.sample(range(1, 14), k=random.randint(1, 2))
        else:
            # Иногда добавляем салонный фильтр (part_id = 4)
            if random.random() < 0.35 and 4 not in matched:
                matched.append(4)

        for part_id in matched:
            if (work_id, part_id) in used_pairs:
                continue
            used_pairs.add((work_id, part_id))

            part = parts[part_id - 1]
            if part_id == 11:
                qty = 4  # 4 свечи зажигания
            elif part_id in (6, 8, 9, 13):
                qty = 2  # парные детали
            else:
                qty = 1

            work_parts.append({
                "work_id": work_id,
                "part_id": part_id,
                "quantity": qty,
                "unit_price": part["price"]
            })

    return work_parts


# ============================================================
# Сохранение CSV
# ============================================================

def save_csv(filename, rows, columns):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Сохранено: {filename} ({len(rows)} записей)")


# ============================================================
# Основной сценарий
# ============================================================

def main():
    print("=== Генерация данных для проекта «Автосервис» ===")
    print("Формат дат: YYYY-MM-DD (ISO)\n")

    clients = generate_clients(n=25)
    masters = generate_masters()
    cars = generate_cars(n_clients=len(clients), n_cars=32)
    parts = generate_parts()
    works = generate_works(masters, n_cars=len(cars), n_works=55)
    work_parts = generate_work_parts(works, parts)

    save_csv("clients.csv", clients,
             ["name", "phone", "email", "registered_at"])
    save_csv("masters.csv", masters,
             ["name", "specialization", "experience_years", "hourly_rate", "hired_at"])
    save_csv("cars.csv", cars,
             ["client_id", "brand", "model", "year", "vin", "license_plate", "mileage"])
    save_csv("parts.csv", parts,
             ["title", "article", "category", "price", "stock_qty"])
    save_csv("works.csv", works,
             ["car_id", "master_id", "title", "work_date", "status", "labor_cost", "duration_hours", "notes"])
    save_csv("work_parts.csv", work_parts,
             ["work_id", "part_id", "quantity", "unit_price"])

    print("\nГенерация CSV завершена успешно.")


if __name__ == "__main__":
    main()
