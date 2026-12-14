# ============================================================
# Семестровый проект: Автосервис (project_autoservice)
# Файл: python/main.py
# Назначение: создание БД SQLite, загрузка CSV, индексы,
#             транзакции, аналитика в pandas, выполнение queries.sql
# ============================================================

import csv
import os
import sqlite3
import pandas as pd

# Пути относительно корня проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "autoservice.db")
SQL_DIR = os.path.join(BASE_DIR, "sql")
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORT_DIR = os.path.join(BASE_DIR, "report")


# ============================================================
# Подключение к БД
# ============================================================

def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    # В SQLite внешние ключи отключены по умолчанию — включаем при каждом подключении
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ============================================================
# Удаление таблиц и создание схемы
# ============================================================

def drop_tables(conn):
    """Удаляет существующие таблицы в порядке, обратном зависимостям FK."""
    tables = ["work_parts", "works", "cars", "parts", "masters", "clients"]
    for table in tables:
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.commit()
    print("Старые таблицы удалены.")


def create_schema(conn):
    """Применяет sql/schema.sql."""
    schema_path = os.path.join(SQL_DIR, "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    print("Схема базы данных создана.")


def create_indexes(conn):
    """Применяет sql/indexes.sql."""
    indexes_path = os.path.join(SQL_DIR, "indexes.sql")
    with open(indexes_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    print("Индексы созданы.")


# ============================================================
# Загрузка данных из CSV (с параметризованными INSERT)
# ============================================================

def load_csv(conn, filename, insert_sql, columns):
    """Загружает CSV и вставляет строки через параметризованный запрос."""
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for row in rows:
        # Пустые строки преобразуем в None -> SQL NULL
        values = tuple(None if row[col] == "" else row[col] for col in columns)
        conn.execute(insert_sql, values)
    conn.commit()
    print(f"Загружено: {filename} ({len(rows)} записей)")


def load_all_data(conn):
    load_csv(
        conn, "clients.csv",
        "INSERT INTO clients (name, phone, email, registered_at) VALUES (?, ?, ?, ?)",
        ["name", "phone", "email", "registered_at"]
    )
    load_csv(
        conn, "masters.csv",
        "INSERT INTO masters (name, specialization, experience_years, hourly_rate, hired_at) "
        "VALUES (?, ?, ?, ?, ?)",
        ["name", "specialization", "experience_years", "hourly_rate", "hired_at"]
    )
    load_csv(
        conn, "cars.csv",
        "INSERT INTO cars (client_id, brand, model, year, vin, license_plate, mileage) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        ["client_id", "brand", "model", "year", "vin", "license_plate", "mileage"]
    )
    load_csv(
        conn, "parts.csv",
        "INSERT INTO parts (title, article, category, price, stock_qty) VALUES (?, ?, ?, ?, ?)",
        ["title", "article", "category", "price", "stock_qty"]
    )
    load_csv(
        conn, "works.csv",
        "INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ["car_id", "master_id", "title", "work_date", "status", "labor_cost", "duration_hours", "notes"]
    )
    load_csv(
        conn, "work_parts.csv",
        "INSERT INTO work_parts (work_id, part_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
        ["work_id", "part_id", "quantity", "unit_price"]
    )


# ============================================================
# Чтение и выполнение queries.sql
# ============================================================

def read_queries_with_comments(filename="queries.sql"):
    """Читает SQL-файл с запросами, извлекая комментарий перед каждым SELECT."""
    path = os.path.join(SQL_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    queries = []
    current_comment = None
    current_sql_lines = []
    in_query = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("--"):
            if not in_query:
                comment_text = stripped[2:].strip()
                if comment_text and not set(comment_text).issubset({"=", "-"}):
                    current_comment = comment_text
            continue
        if stripped == "":
            continue

        in_query = True
        current_sql_lines.append(line.rstrip("\n"))

        if ";" in stripped:
            sql = "\n".join(current_sql_lines).strip()
            if sql.endswith(";"):
                sql = sql[:-1].strip()
            queries.append({
                "comment": current_comment or "",
                "sql": sql
            })
            current_comment = None
            current_sql_lines = []
            in_query = False

    return queries


def run_queries(conn):
    """Выполняет все запросы из sql/queries.sql и печатает результаты."""
    queries = read_queries_with_comments()
    print(f"\n=== Выполнение sql/queries.sql ({len(queries)} запросов) ===\n")

    cur = conn.cursor()
    errors = 0
    for i, item in enumerate(queries, start=1):
        print(f"--- Запрос {i}: {item['comment']} ---")
        try:
            cur.execute(item["sql"])
            rows = cur.fetchall()
            if rows:
                columns = [desc[0] for desc in cur.description]
                print(" | ".join(columns))
                print("-" * 60)
                for row in rows[:8]:
                    print(" | ".join(str(v) for v in row))
                if len(rows) > 8:
                    print(f"... и ещё {len(rows) - 8} строк (всего {len(rows)})")
            else:
                print("(пустой результат)")
        except sqlite3.Error as e:
            errors += 1
            print(f"ОШИБКА: {e}")
        print()

    if errors:
        raise RuntimeError(f"Обнаружено ошибок при выполнении queries.sql: {errors}")
    print(f"Все {len(queries)} запросов выполнены без ошибок.")


# ============================================================
# Демонстрация атомарных транзакций
# ============================================================

def create_work_with_part(conn, car_id, master_id, title, work_date, labor_cost, duration_hours, part_id, qty):
    """
    Транзакция 1: атомарное создание заказ-наряда со списанием запчасти со склада.
    При нехватке остатка на складе выполняется ROLLBACK — все изменения отменяются.
    """
    cur = conn.cursor()
    try:
        # Шаг 1. Проверка остатка запчасти
        cur.execute("SELECT title, price, stock_qty FROM parts WHERE part_id = ?", (part_id,))
        part = cur.fetchone()
        if not part:
            raise ValueError(f"Запчасть part_id={part_id} не найдена")

        part_title, part_price, stock_qty = part
        if stock_qty < qty:
            raise ValueError(
                f"Недостаточно на складе «{part_title}»: доступно {stock_qty}, требуется {qty}"
            )

        # Шаг 2. Создание заказ-наряда
        cur.execute(
            """
            INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes)
            VALUES (?, ?, ?, ?, 'in_progress', ?, ?, 'Создано транзакцией')
            """,
            (car_id, master_id, title, work_date, labor_cost, duration_hours)
        )
        new_work_id = cur.lastrowid

        # Шаг 3. Добавление запчасти в заказ-наряд
        cur.execute(
            "INSERT INTO work_parts (work_id, part_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            (new_work_id, part_id, qty, part_price)
        )

        # Шаг 4. Списание остатка со склада
        cur.execute(
            "UPDATE parts SET stock_qty = stock_qty - ? WHERE part_id = ?",
            (qty, part_id)
        )

        conn.commit()
        print(
            f"[COMMIT] Создан заказ-наряд #{new_work_id}, списано {qty} шт. «{part_title}» "
            f"(остаток: {stock_qty} -> {stock_qty - qty})."
        )
        return new_work_id
    except Exception as e:
        conn.rollback()
        print(f"[ROLLBACK] Транзакция отменена: {e}")
        return None


def complete_work_and_update_mileage(conn, work_id, new_mileage):
    """
    Транзакция 2: перевод заказ-наряда в статус completed и обновление пробега автомобиля.
    """
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT w.status, w.car_id, c.mileage
            FROM works w
            JOIN cars c ON c.car_id = w.car_id
            WHERE w.work_id = ?
            """,
            (work_id,)
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Заказ-наряд #{work_id} не найден")

        status, car_id, current_mileage = row
        if status == "completed":
            raise ValueError(f"Заказ-наряд #{work_id} уже завершён")
        if new_mileage < current_mileage:
            raise ValueError(
                f"Новый пробег ({new_mileage} км) меньше текущего ({current_mileage} км)"
            )

        cur.execute(
            "UPDATE works SET status = 'completed', notes = 'Автомобиль выдан клиенту' WHERE work_id = ?",
            (work_id,)
        )
        cur.execute(
            "UPDATE cars SET mileage = ? WHERE car_id = ?",
            (new_mileage, car_id)
        )
        conn.commit()
        print(
            f"[COMMIT] Заказ-наряд #{work_id} завершён, пробег авто #{car_id} обновлён: "
            f"{current_mileage} -> {new_mileage} км."
        )
    except Exception as e:
        conn.rollback()
        print(f"[ROLLBACK] Транзакция отменена: {e}")


def demo_transactions(conn):
    print("\n=== Демонстрация атомарных транзакций ===")

    # 1. Успешное создание заказ-наряда со списанием запчасти
    create_work_with_part(
        conn, car_id=1, master_id=1,
        title="Плановая замена моторного масла", work_date="2026-10-15",
        labor_cost=2000.0, duration_hours=1.0, part_id=1, qty=1
    )

    # 2. Специальная ошибка: попытка списать 500 шт. (больше остатка) -> ROLLBACK
    create_work_with_part(
        conn, car_id=2, master_id=3,
        title="Крупный ремонт тормозов", work_date="2026-10-16",
        labor_cost=4000.0, duration_hours=2.0, part_id=5, qty=500
    )

    # 3. Успешное завершение заказ-наряда #1 с обновлением пробега
    cur = conn.cursor()
    cur.execute(
        "SELECT c.mileage FROM works w JOIN cars c ON c.car_id = w.car_id WHERE w.work_id = 1"
    )
    old_mileage = cur.fetchone()[0]
    complete_work_and_update_mileage(conn, work_id=1, new_mileage=old_mileage + 150)

    # 4. Ошибка: повторное завершение уже завершённого заказ-наряда -> ROLLBACK
    complete_work_and_update_mileage(conn, work_id=1, new_mileage=old_mileage + 200)


# ============================================================
# Аналитика с использованием pandas (pd.read_sql)
# ============================================================

def export_to_pandas(conn):
    """Демонстрация интеграции SQLite и pandas через параметризованные запросы."""
    print("\n=== Демонстрация pandas (pd.read_sql) ===")

    df_clients = pd.read_sql("SELECT * FROM clients", conn)
    print(f"Загружено клиентов в DataFrame: {len(df_clients)} (первые 3 строки):")
    print(df_clients.head(3).to_string(index=False))
    print()

    df_completed = pd.read_sql(
        "SELECT work_id, title, work_date, labor_cost FROM works WHERE status = ?",
        conn,
        params=("completed",)
    )
    print(f"Завершённых заказ-нарядов: {len(df_completed)}, средняя стоимость работы: {df_completed['labor_cost'].mean():.2f} руб.\n")

    df_masters = pd.read_sql(
        """
        SELECT m.name AS master_name,
               m.specialization,
               COUNT(w.work_id) AS works_count,
               ROUND(COALESCE(SUM(w.labor_cost), 0), 2) AS labor_revenue
        FROM masters m
        LEFT JOIN works w ON w.master_id = m.master_id AND w.status = ?
        GROUP BY m.master_id, m.name, m.specialization
        ORDER BY labor_revenue DESC
        """,
        conn,
        params=("completed",)
    )
    print("Статистика завершённых работ по мастерам:")
    print(df_masters.to_string(index=False))

    os.makedirs(REPORT_DIR, exist_ok=True)
    out_csv = os.path.join(REPORT_DIR, "master_stats.csv")
    df_masters.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"\nАналитическая таблица сохранена в: {out_csv}")


# ============================================================
# Основной сценарий
# ============================================================

def main():
    print("=== Семестровый проект: Автосервис (SQLite) ===\n")

    conn = get_connection()
    drop_tables(conn)
    create_schema(conn)
    load_all_data(conn)
    create_indexes(conn)

    run_queries(conn)
    demo_transactions(conn)
    export_to_pandas(conn)

    conn.close()
    print("\nГотово. База данных сохранена:", DB_PATH)


if __name__ == "__main__":
    main()
