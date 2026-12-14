# ============================================================
# Семестровый проект: Автосервис (project_autoservice)
# Файл: python/benchmark_indexes.py
# Назначение: генерация 5000+ записей и замер производительности
#             запросов ДО и ПОСЛЕ создания индексов (EXPLAIN QUERY PLAN)
# ============================================================

import json
import os
import random
import sqlite3
import time
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL_DIR = os.path.join(BASE_DIR, "sql")
REPORT_DIR = os.path.join(BASE_DIR, "report")
BENCH_DB = os.path.join(BASE_DIR, "autoservice_bench.db")

random.seed(123)


def build_benchmark_db(n_clients=5000, n_works=5000):
    """Создаёт тестовую БД с 5000 клиентов, 5000 авто и 5000 заказ-нарядов."""
    if os.path.exists(BENCH_DB):
        os.remove(BENCH_DB)

    conn = sqlite3.connect(BENCH_DB)
    conn.execute("PRAGMA foreign_keys = ON")

    with open(os.path.join(SQL_DIR, "schema.sql"), "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    surnames = [
        "Иванов", "Петров", "Сидоров", "Кузнецов", "Смирнов", "Попов",
        "Васильев", "Соколов", "Михайлов", "Новиков", "Фёдоров", "Морозов",
        "Волков", "Алексеев", "Лебедев", "Семёнов", "Егоров", "Павлов",
        "Козлов", "Степанов", "Николаев", "Орлов", "Андреев", "Макаров"
    ]
    names = [
        "Иван", "Алексей", "Сергей", "Дмитрий", "Андрей", "Максим",
        "Николай", "Артём", "Владимир", "Роман", "Евгений", "Павел",
        "Антон", "Денис", "Виктор", "Игорь", "Олег", "Кирилл"
    ]
    brands = [("Toyota", "Camry"), ("Kia", "Rio"), ("Hyundai", "Solaris"), ("Lada", "Vesta"), ("Skoda", "Octavia")]
    statuses = ["new", "in_progress", "completed", "cancelled"]
    start_d = date(2026, 1, 1)

    # 1. Клиенты (5000)
    clients_rows = [("Иванов Иван", "+7-900-000-00-01", "client1@mail.ru", "2026-01-01")]
    for i in range(2, n_clients + 1):
        full_name = f"{random.choice(surnames)} {random.choice(names)}"
        if full_name == "Иванов Иван":
            full_name = "Петров Сергей"
        clients_rows.append((
            full_name,
            f"+7-9{i:09d}",
            f"client{i}@mail.ru",
            (start_d + timedelta(days=random.randint(0, 300))).strftime("%Y-%m-%d")
        ))
    conn.executemany(
        "INSERT INTO clients (name, phone, email, registered_at) VALUES (?, ?, ?, ?)",
        clients_rows
    )

    # 2. Мастера (5)
    masters_rows = [
        ("Волков Олег", "engine", 10, 2500.0, "2019-01-10"),
        ("Лебедев Виктор", "chassis", 8, 1900.0, "2020-02-15"),
        ("Орлов Денис", "electrics", 9, 2400.0, "2020-05-01"),
        ("Громов Станислав", "body", 7, 2200.0, "2021-03-10"),
        ("Белов Александр", "diagnostics", 6, 2000.0, "2022-01-20"),
    ]
    conn.executemany(
        "INSERT INTO masters (name, specialization, experience_years, hourly_rate, hired_at) VALUES (?, ?, ?, ?, ?)",
        masters_rows
    )

    # 3. Автомобили (5000)
    cars_rows = []
    for i in range(1, n_clients + 1):
        brand, model = random.choice(brands)
        cars_rows.append((
            i, brand, model, random.randint(2014, 2025),
            f"XW8BENCH{i:09d}", f"А{i:06d}77", random.randint(10000, 180000)
        ))
    conn.executemany(
        "INSERT INTO cars (client_id, brand, model, year, vin, license_plate, mileage) VALUES (?, ?, ?, ?, ?, ?, ?)",
        cars_rows
    )

    # 4. Заказ-наряды (5000)
    works_rows = []
    for i in range(1, n_works + 1):
        works_rows.append((
            random.randint(1, n_clients),
            random.randint(1, 5),
            "Плановое техническое обслуживание",
            (start_d + timedelta(days=random.randint(0, 330))).strftime("%Y-%m-%d"),
            random.choices(statuses, weights=[0.15, 0.20, 0.55, 0.10])[0],
            float(random.randint(1500, 15000)),
            float(random.choice([1.0, 1.5, 2.0, 3.0])),
            None
        ))
    conn.executemany(
        "INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        works_rows
    )
    conn.commit()
    return conn


def measure_query(conn, query, index_name, create_index_sql, n_repeats=3000):
    cur = conn.cursor()
    cur.execute(f"DROP INDEX IF EXISTS {index_name}")
    conn.commit()

    # Без индекса
    cur.execute(f"EXPLAIN QUERY PLAN {query}")
    plan_no_idx = "; ".join(row[3] for row in cur.fetchall())

    start = time.perf_counter()
    for _ in range(n_repeats):
        cur.execute(query)
        cur.fetchall()
    time_no_idx = time.perf_counter() - start

    # Создаём индекс
    cur.execute(create_index_sql)
    conn.commit()

    # С индексом
    cur.execute(f"EXPLAIN QUERY PLAN {query}")
    plan_with_idx = "; ".join(row[3] for row in cur.fetchall())

    start = time.perf_counter()
    for _ in range(n_repeats):
        cur.execute(query)
        cur.fetchall()
    time_with_idx = time.perf_counter() - start

    speedup = time_no_idx / time_with_idx if time_with_idx > 0 else 0.0
    return {
        "index_name": index_name,
        "query": query,
        "n_repeats": n_repeats,
        "plan_no_idx": plan_no_idx,
        "time_no_idx": round(time_no_idx, 4),
        "plan_with_idx": plan_with_idx,
        "time_with_idx": round(time_with_idx, 4),
        "speedup": round(speedup, 2),
    }


def main():
    print("=== Бенчмарк индексов SQLite (5000 клиентов, 5000 заказ-нарядов) ===\n")
    conn = build_benchmark_db(n_clients=5000, n_works=5000)

    results = []

    # Тест 1: поиск клиента по ФИО (одиночный индекс)
    r1 = measure_query(
        conn,
        query="SELECT * FROM clients WHERE name = 'Иванов Иван'",
        index_name="idx_clients_name",
        create_index_sql="CREATE INDEX idx_clients_name ON clients(name)",
        n_repeats=5000
    )
    results.append(r1)

    # Тест 2: фильтрация заказ-нарядов по статусу и диапазону дат (составной индекс)
    r2 = measure_query(
        conn,
        query="SELECT * FROM works WHERE status = 'completed' AND work_date BETWEEN '2026-01-01' AND '2026-01-15'",
        index_name="idx_works_status_date",
        create_index_sql="CREATE INDEX idx_works_status_date ON works(status, work_date)",
        n_repeats=2000
    )
    results.append(r2)

    # Тест 3: поиск заказ-нарядов конкретного автомобиля (индекс на FK)
    r3 = measure_query(
        conn,
        query="SELECT * FROM works WHERE car_id = 1234",
        index_name="idx_works_car",
        create_index_sql="CREATE INDEX idx_works_car ON works(car_id)",
        n_repeats=5000
    )
    results.append(r3)

    conn.close()
    # Удаляем временную БД бенчмарка, чтобы не засорять корень проекта
    if os.path.exists(BENCH_DB):
        os.remove(BENCH_DB)

    for idx, r in enumerate(results, start=1):
        print(f"--- Тест {idx}: {r['index_name']} ({r['n_repeats']} повторений) ---")
        print(f"Запрос:           {r['query']}")
        print(f"План БЕЗ индекса: {r['plan_no_idx']}")
        print(f"Время БЕЗ:        {r['time_no_idx']:.4f} сек.")
        print(f"План С индексом:  {r['plan_with_idx']}")
        print(f"Время С индексом: {r['time_with_idx']:.4f} сек.")
        print(f"Ускорение:        {r['speedup']:.1f}x\n")

    os.makedirs(REPORT_DIR, exist_ok=True)
    out_json = os.path.join(REPORT_DIR, "benchmark_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Результаты бенчмарка сохранены в: {out_json}")


if __name__ == "__main__":
    main()
