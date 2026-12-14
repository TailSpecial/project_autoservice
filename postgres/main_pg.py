# ============================================================
# Семестровый проект: Автосервис (project_autoservice)
# Файл: postgres/main_pg.py
# Назначение: развёртывание БД в PostgreSQL (Neon / локальный сервер),
#             загрузка CSV, выполнение запросов, транзакций и pandas
#
# ОСНОВНЫЕ ОТЛИЧИЯ ОТ python/main.py (SQLite):
#   1. Библиотека psycopg2 вместо встроенного sqlite3.
#   2. Подключение по сети через строку DATABASE_URL (Host/Port/User/Pass/SSL).
#   3. Плейсхолдеры %s вместо ? в параметризованных запросах.
#   4. Не требуется PRAGMA foreign_keys = ON (включено нативно).
#   5. Для pd.read_sql используется движок SQLAlchemy (create_engine).
#   6. Для получения id вставленной строки используется INSERT ... RETURNING work_id.
# ============================================================

import csv
import os
import psycopg2
import pandas as pd
from sqlalchemy import create_engine

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PG_DIR = os.path.join(BASE_DIR, "postgres")
DATA_DIR = os.path.join(BASE_DIR, "data")


def _load_env_file(env_path):
    """Загружает переменные из .env, если они ещё не заданы в окружении."""
    if not os.path.isfile(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


_load_env_file(os.path.join(BASE_DIR, ".env"))

# Строка подключения задаётся через переменную окружения DATABASE_URL (или файл .env)
# Пример: postgresql://user:password@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/autoservice"
)


def get_connection():
    """Устанавливает сетевое соединение с сервером PostgreSQL."""
    return psycopg2.connect(DATABASE_URL)


def execute_sql_file(conn, filename):
    """Выполняет SQL-скрипт целиком в рамках транзакции."""
    path = os.path.join(PG_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print(f"Выполнен скрипт: postgres/{filename}")


def load_csv(conn, filename, insert_sql, columns):
    """Загружает CSV-файл в таблицу PostgreSQL (плейсхолдеры %s)."""
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with conn.cursor() as cur:
        for row in rows:
            values = tuple(None if row[col] == "" else row[col] for col in columns)
            cur.execute(insert_sql, values)
    conn.commit()
    print(f"Загружено в PostgreSQL: {filename} ({len(rows)} записей)")


def load_all_data(conn):
    load_csv(
        conn, "clients.csv",
        "INSERT INTO clients (name, phone, email, registered_at) VALUES (%s, %s, %s, %s)",
        ["name", "phone", "email", "registered_at"]
    )
    load_csv(
        conn, "masters.csv",
        "INSERT INTO masters (name, specialization, experience_years, hourly_rate, hired_at) "
        "VALUES (%s, %s, %s, %s, %s)",
        ["name", "specialization", "experience_years", "hourly_rate", "hired_at"]
    )
    load_csv(
        conn, "cars.csv",
        "INSERT INTO cars (client_id, brand, model, year, vin, license_plate, mileage) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        ["client_id", "brand", "model", "year", "vin", "license_plate", "mileage"]
    )
    load_csv(
        conn, "parts.csv",
        "INSERT INTO parts (title, article, category, price, stock_qty) VALUES (%s, %s, %s, %s, %s)",
        ["title", "article", "category", "price", "stock_qty"]
    )
    load_csv(
        conn, "works.csv",
        "INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        ["car_id", "master_id", "title", "work_date", "status", "labor_cost", "duration_hours", "notes"]
    )
    load_csv(
        conn, "work_parts.csv",
        "INSERT INTO work_parts (work_id, part_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
        ["work_id", "part_id", "quantity", "unit_price"]
    )


def read_queries_with_comments(filename="queries.sql"):
    """Парсит postgres/queries.sql на отдельные запросы с комментариями."""
    path = os.path.join(PG_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    queries, current_comment, current_sql, in_query = [], None, [], False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("--"):
            if not in_query:
                text = stripped[2:].strip()
                if text and not set(text).issubset({"=", "-"}):
                    current_comment = text
            continue
        if not stripped:
            continue
        in_query = True
        current_sql.append(line.rstrip("\n"))
        if ";" in stripped:
            sql = "\n".join(current_sql).strip().rstrip(";").strip()
            queries.append({"comment": current_comment or "", "sql": sql})
            current_comment, current_sql, in_query = None, [], False
    return queries


def run_queries(conn):
    queries = read_queries_with_comments()
    print(f"\n=== Выполнение postgres/queries.sql ({len(queries)} запросов) ===\n")
    with conn.cursor() as cur:
        for i, item in enumerate(queries, start=1):
            print(f"--- Запрос {i}: {item['comment']} ---")
            cur.execute(item["sql"])
            rows = cur.fetchall()
            if rows:
                cols = [d[0] for d in cur.description]
                print(" | ".join(cols))
                for row in rows[:5]:
                    print(" | ".join(str(v) for v in row))
                if len(rows) > 5:
                    print(f"... ещё {len(rows) - 5} строк")
            else:
                print("(пустой результат)")
            print()


def demo_transaction_pg(conn):
    """Атомарная транзакция в PostgreSQL с FOR UPDATE и RETURNING."""
    print("\n=== Демонстрация транзакции PostgreSQL ===")
    with conn.cursor() as cur:
        try:
            cur.execute(
                "SELECT title, price, stock_qty FROM parts WHERE part_id = %s FOR UPDATE",
                (1,)
            )
            title, price, stock_qty = cur.fetchone()
            if stock_qty < 1:
                raise ValueError(f"Нет остатка на складе: {title}")

            cur.execute(
                """
                INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes)
                VALUES (%s, %s, %s, %s, 'in_progress', %s, %s, 'Транзакция PG')
                RETURNING work_id
                """,
                (1, 1, "Плановая замена масла (PG)", "2026-10-15", 2000.00, 1.00)
            )
            new_work_id = cur.fetchone()[0]

            cur.execute(
                "INSERT INTO work_parts (work_id, part_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                (new_work_id, 1, 1, price)
            )
            cur.execute(
                "UPDATE parts SET stock_qty = stock_qty - %s WHERE part_id = %s",
                (1, 1)
            )
            conn.commit()
            print(f"[COMMIT] Создан заказ-наряд #{new_work_id}, списана 1 шт. «{title}».")
        except Exception as e:
            conn.rollback()
            print(f"[ROLLBACK] Транзакция отменена: {e}")


def export_to_pandas_pg():
    """Чтение данных из PostgreSQL в pandas через SQLAlchemy engine."""
    print("\n=== Демонстрация pandas + SQLAlchemy ===")
    sa_url = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
    engine = create_engine(sa_url)
    df = pd.read_sql(
        """
        SELECT m.name AS master_name,
               COUNT(w.work_id) AS completed_works,
               ROUND(COALESCE(SUM(w.labor_cost), 0)::numeric, 2) AS labor_revenue
        FROM masters m
        LEFT JOIN works w ON w.master_id = m.master_id AND w.status = 'completed'
        GROUP BY m.master_id, m.name
        ORDER BY labor_revenue DESC
        """,
        engine
    )
    print(df.to_string(index=False))
    engine.dispose()


def main():
    print("=== Семестровый проект: Автосервис (PostgreSQL) ===\n")
    conn = get_connection()
    try:
        execute_sql_file(conn, "schema.sql")
        load_all_data(conn)
        execute_sql_file(conn, "indexes.sql")
        run_queries(conn)
        demo_transaction_pg(conn)
    finally:
        conn.close()

    export_to_pandas_pg()
    print("\nМиграция и проверка PostgreSQL завершены успешно.")


if __name__ == "__main__":
    main()
